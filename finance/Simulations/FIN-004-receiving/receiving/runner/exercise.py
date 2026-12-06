"""Blind adapter. Input is a synthetic specimen. Emit observed receiver outputs only."""
import contextlib
import io
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from billing import Billing, Invoice, Milestone, Order, PaymentLine, Posting
from ledger import simulate
from forecast import cash_postings
with contextlib.redirect_stdout(io.StringIO()):
    from timing import Provider, release, setup

def ledger_steps(events):
    result = simulate(events)
    return {"outcomes": [row["result"] for row in result["journal"]],
            "sends": result["simulated_submissions"], "posted": result["posted_receipt_count"],
            "balances":result["invoice_balances"], "journal":result["journal"]}

def billing_steps(steps):
    book = Billing()
    results = {}
    for label, action, args in steps:
        try:
            if action == "invoice":
                number, payer, amount, floor, orders = args
                book.register(Invoice(number, payer, amount, floor, orders, datetime.fromisoformat("2026-12-11T09:00:00-06:00")))
                for name in orders:
                    book.orders[name] = Order(number, accepted=True)
            elif action == "settle":
                bank, net, rows = args
                book.settle(bank,net,[PaymentLine(*row) for row in rows])
            elif action == "apply":
                rail,ref,invoice,amount,authorized = args
                if authorized:
                    book.authorize("apply",(rail,ref),invoice,amount)
                book.apply((rail,ref),invoice,amount)
            elif action == "allocate":
                invoice,amounts,authorized = args
                if authorized:
                    book.authorize("allocate",invoice,tuple(sorted(amounts.items())))
                book.allocate(invoice,amounts)
            elif action == "intake":
                contract,milestone,payer,amount,signed,due,complete = args
                m = Milestone(contract,milestone,payer,amount)
                book.intake(m,signed=signed,due=due,copy_complete=complete)
                results[label] = [book.billing[m.key],book.fulfillment[m.key]]
            elif action == "receive":
                results[label] = book.receive_coverage((args[0],args[1],frozenset(args[2])))
            elif action == "receive_current":
                results[label] = book.receive_coverage(book.coverage(args[0]))
            elif action == "reverse":
                bank,ref,rail,source,amount,order = args
                book.reverse(Posting(bank,ref,(rail,source),amount,order))
            elif action == "scope":
                book.orders[args[0]].accepted = args[1]
            elif action == "commitment":
                book.orders[args[0]].commitments.append(args[1])
            elif action == "snapshot":
                invoice=args[0]
                results[label] = {
                    "credit":book.credit(invoice), "balance":book.principal(invoice),
                    "net_cash":book.bank_cash, "fee":book.company_fee,
                    "funded": sorted(book.funded(invoice)), "version":book.revisions[invoice],
                    "schedule":{k:v.schedule for k,v in book.orders.items()},
                    "commitments":{k:v.commitments for k,v in book.orders.items()},
                    "reversals":len(book.reversals), "postings":len(book.lines),
                    "bank_conflicts":sorted(book.bank_conflicts)}
            elif action == "unapplied":
                results[label]=book.unapplied(tuple(args))
            elif action == "link":
                token,payer,invoice,version,amount=args
                book.links[token]=(payer,invoice,version,amount)
            elif action == "outbox_size":
                results[label]=len(book.outbox)
            elif action in ("send_bill","dispute","dispatch"):
                results[label]=getattr(book,action)(*args)
            else:
                raise RuntimeError("Unknown exercise operation")
        except ValueError as exc:
            results[label] = {"exception":str(exc)}
    return results

def timing_steps(steps):
    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        setup(db)
        provider=Provider()
        outputs=[]
        for step in steps:
            action,*args=step
            if action=="feed":
                db.execute("update feed set healthy=? where id=?",args)
            elif action=="invoice":
                db.execute("update invoice set ver=?,due=? where id=?",args)
            elif action=="release":
                outputs.append(release(db,provider,*args))
            elif action=="during_accept":
                notice,version,invoice,new_version,new_due=args
                def change():
                    with db:
                        db.execute("update invoice set ver=?,due=? where id=?",(new_version,new_due,invoice))
                outputs.append(release(db,provider,notice,version,change))
            elif action=="in_flight":
                db.execute("update notice set status='in_flight' where id=?",args)
        return {"outcomes":outputs,"submissions":provider.submissions,
                "references":[list(r) for r in db.execute("select id,status,reference from notice order by id")]}

def execute(block):
    kind,inputs=block
    if kind=="ledger": return ledger_steps(inputs)
    if kind=="billing": return billing_steps(inputs)
    if kind=="timing": return timing_steps(inputs)
    if kind=="forecast": return [cash_postings(snapshot) for snapshot in inputs]
    raise RuntimeError("Unknown receiver")

if __name__=="__main__":
    packet=json.load(sys.stdin)
    print(json.dumps({case:{name:execute(b) for name,b in blocks.items()}
                      for case,blocks in packet.items()},sort_keys=True,indent=2))
