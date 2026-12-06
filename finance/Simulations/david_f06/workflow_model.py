"""Local F06 receiving simulation. Monetary values use integer minor units.
Each method represents a distinct owner or source event. No live endpoints."""
import sqlite3
from decimal import Decimal
from validation_types import Instruction

def cents(value):
    exact = Decimal(value) * 100
    if not exact.is_finite() or exact != exact.to_integral_value():
        raise ValueError("Invalid monetary precision")
    return int(exact)

class Workflow:
    def __init__(self, filename=":memory:"):
        self.db = sqlite3.connect(filename, isolation_level="IMMEDIATE")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS split_authority(id TEXT PRIMARY KEY, beneficiary TEXT, destination TEXT, currency TEXT, amount INTEGER, signer TEXT);
        CREATE TABLE IF NOT EXISTS split_lines(id TEXT, obligation TEXT, installment TEXT, amount INTEGER, PRIMARY KEY(id,obligation,installment));
        CREATE TABLE IF NOT EXISTS transfers(id TEXT PRIMARY KEY, beneficiary TEXT, destination TEXT, currency TEXT, amount INTEGER CHECK(amount>0));
        CREATE TABLE IF NOT EXISTS allocations(receipt TEXT, obligation TEXT, installment TEXT, amount INTEGER, PRIMARY KEY(receipt,obligation,installment));
        CREATE TABLE IF NOT EXISTS confirmations(receipt TEXT, obligation TEXT, installment TEXT, amount INTEGER, PRIMARY KEY(receipt,obligation,installment));
        CREATE TABLE IF NOT EXISTS decisions(id TEXT PRIMARY KEY, obligation TEXT, installment TEXT, beneficiary TEXT, destination TEXT, amount INTEGER, currency TEXT, version INTEGER, signer TEXT, disposition TEXT, satisfied INTEGER, current INTEGER);
        CREATE TABLE IF NOT EXISTS assignments(decision TEXT PRIMARY KEY, sender TEXT, recipient TEXT);
        CREATE TABLE IF NOT EXISTS submissions(ref INTEGER PRIMARY KEY, decision TEXT UNIQUE, obligation TEXT, installment TEXT, UNIQUE(obligation,installment));
        CREATE TABLE IF NOT EXISTS refunds(id TEXT PRIMARY KEY, ceiling INTEGER, reserved INTEGER, settled INTEGER DEFAULT 0, revision INTEGER DEFAULT 0, closed INTEGER DEFAULT 0, released INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS balances(id TEXT PRIMARY KEY, due INTEGER, settled INTEGER DEFAULT 0, revision INTEGER DEFAULT 0, closed INTEGER DEFAULT 0, mateo INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS postings(kind TEXT,id TEXT,revision INTEGER,delta INTEGER CHECK(delta>0),PRIMARY KEY(kind,id,revision));
        CREATE TABLE IF NOT EXISTS invoices(id TEXT PRIMARY KEY,total INTEGER,credit INTEGER,revision INTEGER DEFAULT 0,held INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,signed_invoice TEXT,mapped_invoice TEXT,held INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS exceptions(invoice TEXT,order_id TEXT,owner TEXT,next_update TEXT,PRIMARY KEY(invoice,order_id));
        CREATE TABLE IF NOT EXISTS field_receipts(owner TEXT,order_id TEXT,revision INTEGER,held INTEGER,PRIMARY KEY(owner,order_id,revision));
        """)
    def record_split_decision(self, decision, signer, beneficiary, destination, currency, amount, lines):
        with self.db:
            self.db.execute("INSERT INTO split_authority VALUES(?,?,?,?,?,?)",(decision,beneficiary,destination,currency,amount,signer))
            self.db.executemany("INSERT INTO split_lines VALUES(?,?,?,?)",[(decision,*line) for line in lines])
    def transfer(self, ref, beneficiary, destination, currency, total, authorized_lines, split_decision=None):
        # Immutable verified payment and exact permitted allocation schedule. Multiple
        # lines are supplied only for a combined transfer expressly authorized as such.
        if any(a <= 0 for _,_,a in authorized_lines) or sum(a for _,_,a in authorized_lines)!=total:
            raise ValueError("Allocations must exhaust verified transfer exactly")
        if len(authorized_lines)>1:
            approval=self.db.execute("SELECT beneficiary,destination,currency,amount,signer FROM split_authority WHERE id=?",(split_decision,)).fetchone()
            lines=self.db.execute("SELECT obligation,installment,amount FROM split_lines WHERE id=?",(split_decision,)).fetchall()
            if approval!=(beneficiary,destination,currency,total,"Operating Founder") or sorted(lines)!=sorted(authorized_lines):
                raise ValueError("Combined allocation requires matching personal Founder authority")
        with self.db:
            self.db.execute("INSERT INTO transfers VALUES(?,?,?,?,?)",(ref,beneficiary,destination,currency,total))
            self.db.executemany("INSERT INTO allocations VALUES(?,?,?,?)",[(ref,*a) for a in authorized_lines])
    def confirm(self,ref,request):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            key=(ref,request.obligation,request.installment)
            truth=self.db.execute("""SELECT t.beneficiary,t.destination,t.currency,a.amount
                   FROM transfers t JOIN allocations a ON t.id=a.receipt
                   WHERE t.id=? AND a.obligation=? AND a.installment=?""",key).fetchone()
            if truth!=(request.beneficiary,request.destination_ref,request.currency,cents(request.amount)):
                return "hold"
            cur=self.db.execute("INSERT OR IGNORE INTO confirmations VALUES(?,?,?,?)",(*key,cents(request.amount)))
            return "accepted" if cur.rowcount else "existing"
    @staticmethod
    def fields(i):
        return (i.obligation,i.installment,i.beneficiary,i.destination_ref,cents(i.amount),i.currency,i.version)
    def record_decision(self,ref,instruction,signer,disposition,conditions_met=True,current=True):
        with self.db:
            self.db.execute("INSERT INTO decisions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                            (ref,*self.fields(instruction),signer,disposition,conditions_met,current))
    def assign(self,ref,sender,recipient):
        with self.db:
            self.db.execute("INSERT INTO assignments VALUES(?,?,?)",(ref,sender,recipient))
    def submit(self,ref,instruction,actor):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("""SELECT d.obligation,d.installment,d.beneficiary,d.destination,d.amount,d.currency,d.version,
               d.signer,d.disposition,d.satisfied,d.current,a.sender,a.recipient FROM decisions d
               JOIN assignments a ON a.decision=d.id WHERE d.id=?""",(ref,)).fetchone()
            if actor!="Lydia" or row!=(*self.fields(instruction),"Operating Founder","authorized",1,1,"Owen","Lydia"):
                return None
            previous=self.db.execute("SELECT ref,decision FROM submissions WHERE obligation=? AND installment=?",
                                     (instruction.obligation,instruction.installment)).fetchone()
            if previous:
                return previous[0] if previous[1]==ref else None
            return self.db.execute("INSERT INTO submissions(decision,obligation,installment) VALUES(?,?,?)",
                                   (ref,instruction.obligation,instruction.installment)).lastrowid
    def open_refund(self,ref,ceiling,reserved):
        with self.db:self.db.execute("INSERT INTO refunds(id,ceiling,reserved) VALUES(?,?,?)",(ref,ceiling,reserved))
    def open_advance(self,ref,due):
        with self.db:self.db.execute("INSERT INTO balances(id,due) VALUES(?,?)",(ref,due))
    def observe(self,kind,ref,revision,cumulative,terminal=False):
        # Revision is the verified source revision, independent of delivery order.
        table={"refund":"refunds","advance":"balances"}[kind]
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old,rev,closed=self.db.execute(f"SELECT settled,revision,closed FROM {table} WHERE id=?",(ref,)).fetchone()
            if revision<rev:return 0
            if revision==rev:
                if (old,bool(closed))!=(cumulative,bool(terminal)):raise ValueError("Conflicting source revision")
                return 0
            if cumulative<old or (closed and (cumulative!=old or not terminal)):
                raise ValueError("Trace conflicting effect or separate reversal")
            delta=cumulative-old
            if delta:self.db.execute("INSERT INTO postings VALUES(?,?,?,?)",(kind,ref,revision,delta))
            self.db.execute(f"UPDATE {table} SET settled=?, revision=?,closed=? WHERE id=?",(cumulative,revision,terminal,ref))
            if kind=="refund" and terminal and not closed:
                self.db.execute("UPDATE refunds SET released=max(0,reserved-settled) WHERE id=?",(ref,))
            return delta
    def refund_status(self,ref,other_claim=0,retained=0):
        ceiling,settled,reserved,closed,released=self.db.execute("SELECT ceiling,settled,reserved,closed,released FROM refunds WHERE id=?",(ref,)).fetchone()
        available=max(0,ceiling-settled-other_claim-retained) if closed else 0
        return available,max(0,reserved-settled-released),released
    def mateo_accept(self,ref):
        with self.db:self.db.execute("UPDATE balances SET mateo=1 WHERE id=? AND closed=1 AND settled=due",(ref,))
    def field_ready(self,ref):
        return bool(self.db.execute("SELECT (mateo AND closed AND settled=due) FROM balances WHERE id=?",(ref,)).fetchone()[0])
    def register_invoice(self,invoice,total,credit):
        with self.db:self.db.execute("INSERT INTO invoices(id,total,credit,held) VALUES(?,?,?,?)",(invoice,total,credit,2*credit<total))
    def register_order(self,order,invoice,mapping):
        with self.db:
            held=self.db.execute("SELECT held FROM invoices WHERE id=?",(invoice,)).fetchone()[0]
            self.db.execute("INSERT INTO orders(id,signed_invoice,mapped_invoice,held) VALUES(?,?,?,?)",(order,invoice,mapping,bool(held or invoice!=mapping)))
    def coverage(self,invoice,revision,status,credit,next_update):
        if status not in {"unknown","settled","no effect"}:raise ValueError(status)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            total,rev=self.db.execute("SELECT total,revision FROM invoices WHERE id=?",(invoice,)).fetchone()
            if revision<=rev:return "stale or replay"
            hold=status=="unknown" or 2*credit<total
            self.db.execute("UPDATE invoices SET credit=?,revision=?,held=? WHERE id=?",(credit,revision,hold,invoice))
            # Signed scope identifies potential dependencies even if the live mapping is incomplete.
            candidates=self.db.execute("SELECT id,signed_invoice,mapped_invoice FROM orders WHERE signed_invoice=? OR mapped_invoice=?",(invoice,invoice)).fetchall()
            if not candidates:
                self.db.execute("INSERT OR REPLACE INTO exceptions VALUES(?,?,?,?)",(invoice,"unresolved order scope","Elise",next_update))
                return "verify dependent orders"
            for order,signed,mapped in candidates:
                ambiguous=signed!=mapped
                if ambiguous:
                    self.db.execute("INSERT OR REPLACE INTO exceptions VALUES(?,?,?,?)",(invoice,order,"Elise",next_update))
                else:self.db.execute("DELETE FROM exceptions WHERE invoice=? AND order_id=?",(invoice,order))
                self.db.execute("UPDATE orders SET held=? WHERE id=?",(bool(hold or ambiguous),order))
            return "updated"
    def field_receipt(self,owner,order):
        if owner not in {"Aaron","Beatrice"}:raise ValueError(owner)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            rev,held=self.db.execute("""SELECT i.revision,o.held FROM orders o
                    JOIN invoices i ON i.id=o.signed_invoice WHERE o.id=?""",(order,)).fetchone()
            self.db.execute("INSERT OR IGNORE INTO field_receipts VALUES(?,?,?,?)",(owner,order,rev,held))
            return "held" if held else "funding gate clear"
