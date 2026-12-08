"""Replay the five Council scenarios against an offline SQLite record of movements and receipts."""
import json
from pathlib import Path
from dataclasses import replace
from workflow_model import Workflow,cents
from validation_checks import ADVANCE

observations={}
def check(group, name, actual, expected):
    assert actual==expected,(name,actual,expected)
    observations.setdefault(group,{})[name]=actual

def receipt_test():
    b=Workflow(); A=ADVANCE; B=replace(A,obligation="job-B/photography")
    def source(ref,total,lines):b.transfer(ref,A.beneficiary,A.destination_ref,A.currency,cents(total),[(i.obligation,i.installment,cents(i.amount)) for i in lines])
    source("single",1200,[A]);g="receipt_allocation"
    check(g,"wrong first and replay",[b.confirm("single",B) for _ in range(2)],["hold","hold"])
    wrong_amount=replace(A,amount=1100)
    check(g,"wrong amount and replay",[b.confirm("single",wrong_amount) for _ in range(2)],["hold","hold"])
    check(g,"no accepted allocation before a match",b.db.execute("select count(*) from confirmations").fetchone()[0],0)
    check(g,"correct job and replay",[b.confirm("single",A) for _ in range(2)],["accepted","existing"])
    # Separate obligations and payment to exercise an explicitly combined instruction.
    C=replace(A,obligation="job-C/photography");D=replace(A,obligation="job-D/photography")
    split=[(i.obligation,i.installment,cents(i.amount)) for i in (C,D)]
    try:source("unauthorized",2400,[C,D])
    except ValueError as error:check(g,"combined transfer without explicit authority",str(error),"Combined allocation requires matching personal Founder authority")
    else:raise AssertionError("Missing combined-transfer authority accepted")
    b.record_split_decision("split-9","Operating Founder",A.beneficiary,A.destination_ref,A.currency,cents(2400),split)
    b.transfer("combined",A.beneficiary,A.destination_ref,A.currency,cents(2400),split,"split-9")
    check(g,"invalid, excess, valid, duplicate and second allocation",
          [b.confirm("combined",x) for x in (A,replace(C,amount=1250),C,C,D)],["hold","hold","accepted","existing","accepted"])
    check(g,"combined confirmed count and sum (cents)",b.db.execute("select count(*),sum(amount) from confirmations where receipt='combined'").fetchone(),(2,cents(2400)))
    b.db.close()

def refund_test():
    b=Workflow();r="old-$900";g="partial_refund";b.open_refund(r,cents(800),cents(900))
    states=[];postings=[]
    for rev,total,terminal in [(1,0,False),(2,500,False),(3,500,True),(3,500,True)]:
        postings.append(b.observe("refund",r,rev,cents(total),terminal))
        states.append(b.refund_status(r))
    check(g,"available, outstanding reservation, released (cents)",states,
          [(0,cents(900),0),(0,cents(400),0),(cents(300),0,cents(400)),(cents(300),0,cents(400))])
    check(g,"posted deltas (cents)",postings,[0,cents(500),0,0])
    check(g,"qualified availability after $100 retention and $50 other claim",b.refund_status(r,cents(50),cents(100))[0],cents(150))
    check(g,"refund movement rows and sum",b.db.execute("select count(*),sum(delta) from postings").fetchone(),(1,cents(500)))
    b.db.close()

def execution_test():
    b=Workflow();g="execution";a=ADVANCE
    cases=[("deferred","Operating Founder","deferred",True,True,"Owen","Lydia"),
           ("unverified signer","unverified","authorized",True,True,"Owen","Lydia"),
           ("condition open","Operating Founder","authorized",False,True,"Owen","Lydia"),
           ("sent only to David","Operating Founder","authorized",True,True,"Owen","David"),
           ("wrong assigner","Operating Founder","authorized",True,True,"David","Lydia"),
           ("stale disposition","Operating Founder","authorized",True,False,"Owen","Lydia")]
    for name,signer,disposition,met,current,sender,target in cases:
        b.record_decision(name,a,signer,disposition,met,current);b.assign(name,sender,target)
        check(g,name,b.submit(name,a,"Lydia"),None)
    b.record_decision("personal-7",a,"Operating Founder","authorized");b.assign("personal-7","Owen","Lydia")
    check(g,"David cannot execute",b.submit("personal-7",a,"David"),None)
    check(g,"wrong job, same amount",b.submit("personal-7",replace(a,obligation="job-B/photography"),"Lydia"),None)
    check(g,"blocked transfers reached processor",b.db.execute("select count(*) from submissions").fetchone()[0],0)
    first=b.submit("personal-7",a,"Lydia");second=b.submit("personal-7",a,"Lydia")
    check(g,"two deliveries returned same original reference",first==second and first is not None,True)
    check(g,"processor submissions",b.db.execute("select count(*) from submissions").fetchone()[0],1)
    b.db.close()

def coverage_test():
    b=Workflow();g="order_coverage"
    b.register_invoice("group",cents(3000),cents(1500));b.register_invoice("other",cents(1000),cents(500))
    b.register_order("A","group","group");b.register_order("B","group",None);b.register_order("C","other","other")
    def classify():
        return {o:tuple(b.field_receipt(actor,o) for actor in ["Aaron","Beatrice"]) for o in ["A","B","C"]}
    expected={"A":("held","held"),"B":("held","held"),"C":("funding gate clear","funding gate clear")}
    b.coverage("group",20,"unknown",cents(1500),"15:15 Central")
    check(g,"uncertainty: schedule and dispatch",classify(),expected)
    check(g,"unmapped order owner and update",b.db.execute("select order_id,owner,next_update from exceptions").fetchall(),[("B","Elise","15:15 Central")])
    b.coverage("group",22,"settled",cents(1000),"15:30 Central")
    check(g,"settlement: schedule and dispatch",classify(),expected)
    check(g,"old no-effect event",b.coverage("group",21,"no effect",cents(1500),"15:30 Central"),"stale or replay")
    check(g,"actual receipt states after stale event",classify(),expected)
    check(g,"distinct recorded field receipts at settlement revision",b.db.execute("select count(*) from field_receipts where revision=22 and held=1").fetchone()[0],4)
    b.register_invoice("unmapped",cents(2000),cents(1000))
    check(g,"empty mapping requires named investigation",b.coverage("unmapped",1,"unknown",cents(1000),"16:00 Central"),"verify dependent orders")
    check(g,"empty mapping retained with update",b.db.execute("select owner,next_update from exceptions where invoice='unmapped'").fetchone(),("Elise","16:00 Central"))
    b.db.close()

def advance_test():
    b=Workflow();g="cumulative_advance";ref="provider-attempt";b.open_advance(ref,cents(1200));deltas=[];gates=[]
    for rev,total,closed in [(1,1100,False),(1,1100,False),(2,1200,True)]:
        deltas.append(b.observe("advance",ref,rev,cents(total),closed))
        gates.append(b.field_ready(ref))
        if not closed:b.mateo_accept(ref)
    check(g,"new ledger movements (cents)",deltas,[cents(1100),0,cents(100)])
    check(g,"field readiness before full receipt",gates,[False,False,False])
    b.mateo_accept(ref);check(g,"field readiness after full receipt",b.field_ready(ref),True)
    check(g,"rows and total",b.db.execute("select count(*),sum(delta) from postings").fetchone(),(2,cents(1200)))
    b.db.close()

if __name__=="__main__":
    for test in [receipt_test,refund_test,execution_test,coverage_test,advance_test]:test()
    expected=json.loads(Path(__file__).with_name("scenarios.json").read_text())
    assert set(expected)==set(observations)
    print(json.dumps({"groups_passed":len(observations),"checks_passed":sum(map(len,observations.values())),"observations":observations},indent=2))
