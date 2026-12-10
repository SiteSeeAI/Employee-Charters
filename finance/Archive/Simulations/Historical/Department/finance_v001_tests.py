"""Finance v0.01 Council reference model. Run: python finance_v001_tests.py -v
Synthetic role labels, integer cents and local SQLite. No external integrations.
"""
import hashlib
import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

FOUNDER = "Operating Founder"
MANAGERS = {"David": "Owen", "Lydia": "Owen", "Miles": "Owen", "Elise": "Helen"}
SCHEMA = """
CREATE TABLE invoices (invoice TEXT PRIMARY KEY, payer TEXT, total INTEGER);
CREATE TABLE scoped_orders (invoice TEXT, job TEXT, accepted INTEGER, PRIMARY KEY(invoice, job));
CREATE TABLE postings (account TEXT, reference TEXT, facts TEXT, PRIMARY KEY(account, reference));
CREATE TABLE allocations (account TEXT, reference TEXT, invoice TEXT, cents INTEGER, PRIMARY KEY(account,reference,invoice));
CREATE TABLE actions (obligation TEXT PRIMARY KEY, attempt TEXT, instruction TEXT, cents INTEGER, status TEXT, provider_ref TEXT, receipt TEXT);
CREATE TABLE advances (assignment TEXT PRIMARY KEY, attempt TEXT, amount INTEGER, status TEXT, mateo_ack INTEGER);
CREATE TABLE refunds (obligation TEXT PRIMARY KEY, source TEXT, cents INTEGER, status TEXT);
CREATE TABLE cash_returns (source TEXT, reference TEXT, delta INTEGER, PRIMARY KEY(source,reference));
CREATE TABLE morning_dispatch (day TEXT PRIMARY KEY, due_utc TEXT, actual_utc TEXT, late INTEGER, receipt TEXT);
CREATE TABLE requests (decision_id TEXT, version INTEGER, link TEXT UNIQUE, opened TEXT, payload_hash TEXT, current INTEGER, PRIMARY KEY(decision_id, version));
CREATE TABLE notices (decision_id TEXT, version INTEGER, channel TEXT, body TEXT, link TEXT, attempt INTEGER, state TEXT, due TEXT, actual TEXT, provider_ref TEXT, PRIMARY KEY(decision_id, version, channel));
CREATE TABLE sends (seq INTEGER PRIMARY KEY AUTOINCREMENT, decision_id TEXT, version INTEGER, channel TEXT, attempt INTEGER, state TEXT, actual TEXT, UNIQUE(decision_id,version,channel,attempt));
CREATE TABLE dispositions (decision_id TEXT, version INTEGER, actor TEXT, choice TEXT, source TEXT, PRIMARY KEY(decision_id,version));
CREATE TABLE replies (transport_ref TEXT PRIMARY KEY, decision_id TEXT, version INTEGER, channel TEXT, state TEXT);
CREATE TABLE reports (day TEXT, revision INTEGER, facts TEXT, prior INTEGER, verified_by TEXT, recipient TEXT, dispatch_ref TEXT, PRIMARY KEY(day,revision));
"""

def ident(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

@dataclass(frozen=True)
class Instruction:
    obligation: str
    version: int
    beneficiary: str
    destination: str
    amount: int
    currency: str = "USD"
    kind: str = "provider advance"

class Docket:
    """One decision instance. A new transaction always needs a new exact docket."""
    def __init__(self, decision_id, worker, instruction):
        self.id = decision_id
        self.chain = [worker, MANAGERS[worker], "Daniel", "Maya"]
        self.instruction = instruction
        self.views = []
        self.decision = None
        self.receipts = []

    def advise(self, actor, recommendation, reason, dissent=""):
        index = len(self.views)
        require(index < len(self.chain) and actor == self.chain[index], "wrong review stage")
        require(recommendation and reason, "missing recommendation or reason")
        self.views.append((actor,recommendation,reason,dissent))

    def decide(self, actor, disposition):
        require(actor == FOUNDER and len(self.views) == len(self.chain), "Founder and complete advice required")
        require(self.decision is None and disposition in ("approve","decline","return"), "invalid disposition")
        self.decision = (actor, disposition, self.fingerprint())

    def fingerprint(self):
        return ident((self.id,asdict(self.instruction),self.views))

    def receive(self, actor, decision_ref):
        require(self.decision is not None and decision_ref == self.decision[2], "wrong decision")
        index = len(self.receipts)
        require(index < len(self.chain) and actor == self.chain[::-1][index], "wrong return stage")
        self.receipts.append((actor,decision_ref))

    def authorizes(self, instruction):
        return (self.decision == (FOUNDER,"approve",self.fingerprint())
                and self.instruction == instruction
                and [actor for actor,_ in self.receipts] == self.chain[::-1])

def ready(i,decision="D1",worker="David",disposition="approve"):
    d = Docket(decision,worker,i)
    for role in d.chain:
        d.advise(role,"Pay the validated installment","The signed terms and amount agree")
    d.decide(FOUNDER,disposition)
    for role in reversed(d.chain):
        d.receive(role,d.decision[2])
    return d

@contextmanager
def tx(path):
    with closing(sqlite3.connect(path,timeout=10)) as c:
        c.execute("BEGIN IMMEDIATE")
        try:
            yield c
        except Exception:
            c.rollback()
            raise
        else:
            c.commit()

def posting(c,account,reference,payer,amount,allocation):
    facts = ident((payer,amount,allocation))
    prior = c.execute("SELECT facts FROM postings WHERE account=? AND reference=?",(account,reference)).fetchone()
    if prior:
        require(prior[0] == facts, "conflicting bank reference")
        return
    require(sum(allocation.values()) == amount, "unallocated amount")
    for invoice,part in allocation.items():
        owner=c.execute("SELECT payer FROM invoices WHERE invoice=?",(invoice,)).fetchone()
        require(owner == (payer,) and amount*part>0,"unsupported invoice allocation")
    c.execute("INSERT INTO postings VALUES(?,?,?)",(account,reference,facts))
    c.executemany("INSERT INTO allocations VALUES(?,?,?,?)",[(account,reference,inv,value) for inv,value in allocation.items()])

def clearance(c,invoice):
    due=c.execute("SELECT total FROM invoices WHERE invoice=?",(invoice,)).fetchone()[0]
    paid=c.execute("SELECT COALESCE(sum(cents),0) FROM allocations WHERE invoice=?",(invoice,)).fetchone()[0]
    return {r[0] for r in c.execute("SELECT job FROM scoped_orders WHERE invoice=? AND accepted=1",(invoice,))} if paid*2>=due else set()

def dispatch(c,actor,d,i,attempt):
    require(actor=="Lydia" and d.authorizes(i), "current exact Founder decision and return receipts required")
    old=c.execute("SELECT instruction,status,attempt FROM actions WHERE obligation=?",(i.obligation,)).fetchone()
    if old:
        require(old[0]==ident(asdict(i)),"prior instruction still owns installment")
        return old[2]
    c.execute("INSERT INTO actions VALUES(?,?,?,?,?,?,?)",(i.obligation,attempt,ident(asdict(i)),i.amount,"uncertain",None,d.decision[2]))
    return attempt

def confirm(c,i,attempt,processor_ref):
    row=c.execute("SELECT attempt,instruction,status,provider_ref FROM actions WHERE obligation=?",(i.obligation,)).fetchone()
    require(row and row[0]==attempt and row[1]==ident(asdict(i)),"processor evidence mismatches recorded attempt")
    require(row[2]!="confirmed" or row[3]==processor_ref,"conflicting receipt")
    c.execute("UPDATE actions SET status='confirmed',provider_ref=? WHERE obligation=?",(processor_ref,i.obligation))
    if i.kind=="provider advance":
        c.execute("INSERT OR IGNORE INTO advances VALUES(?,?,?,'confirmed',0)",(i.obligation,attempt,i.amount))

def acknowledge_advance(c,actor,obligation,attempt,amount):
    require(actor=="Mateo","wrong Operations owner")
    cursor=c.execute("UPDATE advances SET mateo_ack=1 WHERE assignment=? AND attempt=? AND amount=? AND status='confirmed'",(obligation,attempt,amount))
    require(cursor.rowcount==1,"no matching advance receipt")

def available(c,source,except_key=""):
    cash=c.execute("SELECT COALESCE(SUM(delta),0) FROM cash_returns WHERE source=?",(source,)).fetchone()[0]
    held=c.execute("SELECT COALESCE(SUM(cents),0) FROM refunds WHERE source=? AND obligation!=? AND status IN ('pending','uncertain','settled')",(source,except_key)).fetchone()[0]
    return max(0,cash-held)

def reserve(c,source,request,amount):
    require(amount>0 and amount<=available(c,source),"refund exceeds available original payment")
    c.execute("INSERT INTO refunds VALUES(?,?,?,'pending')",(request,source,amount))

def release_refund(c,source,i,d):
    row=c.execute("SELECT source,cents,status FROM refunds WHERE obligation=?",(i.obligation,)).fetchone()
    require(row==(source,i.amount,"pending") and i.kind=="refund","refund differs from reservation")
    require(i.amount<=available(c,source,i.obligation),"original balance changed")
    attempt=dispatch(c,"Lydia",d,i,"refund/"+i.obligation)
    c.execute("UPDATE refunds SET status='uncertain' WHERE obligation=?",(i.obligation,))
    return attempt

def dispatch_report(c,day,revision,facts,prior=None,route=("Miles","Owen","Daniel","Maya",FOUNDER)):
    require(tuple(route)==("Miles","Owen","Daniel","Maya",FOUNDER),"report must pass through the reporting chain")
    require(facts["activity"]>=0 and "reconciled" in facts,"missing evidence status")
    require(facts["reconciled"] or all(facts.get(k) for k in ("missing","owner","next_update","affected")),"missing gap owner or next update")
    if revision>1:
        require(prior==revision-1 and c.execute("SELECT 1 FROM reports WHERE day=? AND revision=?",(day,prior)).fetchone(),"missing prior version")
    else:
        require(revision==1 and prior is None,"invalid first edition")
    content=json.dumps(facts,sort_keys=True)
    existing=c.execute("SELECT facts,dispatch_ref FROM reports WHERE day=? AND revision=?",(day,revision)).fetchone()
    if existing:
        require(existing[0]==content,"existing report requires linked correction")
        return existing[1]
    receipt=f"synthetic-receipt/{day}/v{revision}"
    c.execute("INSERT INTO reports VALUES(?,?,?,?,?,?,?)",(day,revision,content,prior,"Daniel",FOUNDER,receipt))
    return receipt


CENTRAL = ZoneInfo("America/Chicago")
CHANNELS = ("SMS","email")

def morning_due(day):
    """09:00 local wall time across calendar/offset transitions."""
    return datetime.combine(day,time(9),tzinfo=CENTRAL).astimezone(timezone.utc)

def report_tick(c,day,now,facts):
    require(now.tzinfo is not None,"absolute delivery time required")
    due=morning_due(day)
    if now < due:
        return None
    prior=c.execute("SELECT receipt FROM morning_dispatch WHERE day=?",(day.isoformat(),)).fetchone()
    if prior:
        return prior[0]
    receipt=dispatch_report(c,day.isoformat(),1,facts)
    c.execute("INSERT INTO morning_dispatch VALUES(?,?,?,?,?)",
              (day.isoformat(),due.isoformat(),now.astimezone(timezone.utc).isoformat(),int(now>due),receipt))
    return receipt

def submit_request(c,docket,actor,now):
    require(actor=="Maya" and [v[0] for v in docket.views]==docket.chain,"Maya requires complete ordered advice")
    decision_id=docket.id
    ver=docket.instruction.version
    digest=docket.fingerprint()
    prior=c.execute("SELECT version,link,payload_hash,current FROM requests WHERE decision_id=? ORDER BY version DESC LIMIT 1",(decision_id,)).fetchone()
    if prior:
        if prior[0]==ver:
            require(prior[3] and prior[2]==digest,"payload changed without a revision")
            return prior[1]
        require(ver>prior[0],"obsolete version")
        c.execute("UPDATE requests SET current=0 WHERE decision_id=?",(decision_id,))
    link="https://finance.example.invalid/decision/"+digest
    body=f"{decision_id} v{ver} requires your decision. {link}"
    c.execute("INSERT INTO requests VALUES(?,?,?,?,?,1)",(decision_id,ver,link,now.isoformat(),digest))
    for channel in CHANNELS:
        c.execute("INSERT INTO notices VALUES(?,?,?,?,?,0,'queued',?,NULL,NULL)",(decision_id,ver,channel,body,link,now.isoformat()))
    return link

def send_channels(c,docket,now,outcomes):
    """Send both first attempts in order; an unknown first result never suppresses the other."""
    key=(docket.id,docket.instruction.version)
    current=c.execute("SELECT current FROM requests WHERE decision_id=? AND version=?",key).fetchone()
    require(current==(1,),"obsolete request")
    for channel in CHANNELS:
        state,attempt=c.execute("SELECT state,attempt FROM notices WHERE decision_id=? AND version=? AND channel=?",(*key,channel)).fetchone()
        if state not in ("queued","retry"):
            continue
        attempt+=1
        result=outcomes[channel]
        require(result in ("delivered","failed","uncertain"),"unrecognized synthetic transport outcome")
        ref=f"{channel}/{key[0]}/v{key[1]}/a{attempt}"
        c.execute("INSERT INTO sends(decision_id,version,channel,attempt,state,actual) VALUES(?,?,?,?,?,?)",(*key,channel,attempt,result,now.isoformat()))
        c.execute("UPDATE notices SET attempt=?,state=?,actual=?,provider_ref=? WHERE decision_id=? AND version=? AND channel=?",
                  (attempt,result,now.isoformat(),ref,*key,channel))

def reconcile_notice(c,key,channel,provider_ref,verified_state):
    require(verified_state in ("failed","delivered"),"definitive external evidence required")
    row=c.execute("SELECT state,provider_ref FROM notices WHERE decision_id=? AND version=? AND channel=?",(*key,channel)).fetchone()
    require(row and row[1]==provider_ref and row[0] in ("uncertain",verified_state),"wrong provider attempt")
    c.execute("UPDATE notices SET state=? WHERE decision_id=? AND version=? AND channel=?",(verified_state,*key,channel))

def retry_failed_notice(c,key,channel):
    cur=c.execute("UPDATE notices SET state='retry' WHERE decision_id=? AND version=? AND channel=? AND state='failed'",(*key,channel))
    require(cur.rowcount==1,"reconciliation required before repeat delivery")

def reply(c,actor,link,channel,transport_ref,choice):
    require(actor==FOUNDER and channel in CHANNELS and choice in ("approve","decline","return"),"verified Founder identity and disposition required")
    target=c.execute("SELECT decision_id,version,current FROM requests WHERE link=?",(link,)).fetchone()
    require(target and target[2],"obsolete or unknown link")
    key=target[:2]
    old=c.execute("SELECT decision_id,version,channel,state FROM replies WHERE transport_ref=?",(transport_ref,)).fetchone()
    if old:
        require(old[:3]==(*key,channel),"transport reference reused")
        return old[3]
    existing=c.execute("SELECT choice FROM dispositions WHERE decision_id=? AND version=?",key).fetchone()
    if existing:
        result="duplicate" if existing[0]==choice else "conflict requires Founder clarification"
    else:
        c.execute("INSERT INTO dispositions VALUES(?,?,?,?,?)",(*key,actor,choice,channel))
        result="recorded"
    c.execute("INSERT INTO replies VALUES(?,?,?,?,?)",(transport_ref,*key,channel,result))
    return result

def packet(i):
    d=Docket("money-queue-1","David",i)
    for actor in d.chain: d.advise(actor,"approve","Documented basis")
    return d

class TestFinance(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"model.db"
        self.i=Instruction("assignment-7/advance",1,"Photo Co","account-1",120000)
        with tx(self.path) as c:
            c.executescript(SCHEMA)
            c.executemany("INSERT INTO invoices VALUES(?,?,?)",[("A","Group",300000),("B","Group",300000),("C","Other",300000)])
            c.executemany("INSERT INTO scoped_orders VALUES(?,?,?)",[("A","Harbor",1),("B","Cedar",1),("C","Other hotel",1)])
            c.execute("INSERT INTO cash_returns VALUES('paid-1','charge',150000)")
    def test_01_wrong_invoice(self):
        with tx(self.path) as c:
            posting(c,"bank","p1","Group",150000,{"A":150000})
            self.assertEqual(clearance(c,"A"),{"Harbor"})
            self.assertFalse(clearance(c,"B"))
            with self.assertRaises(ValueError):
                posting(c,"bank","p2","Other",150000,{"B":150000})
    def test_02_explicit_group_allocation(self):
        with tx(self.path) as c:
            posting(c,"bank","p1","Group",300000,{"A":150000,"B":150000})
            self.assertEqual(clearance(c,"A")|clearance(c,"B"),{"Harbor","Cedar"})
            self.assertFalse(clearance(c,"C"))
            c.execute("UPDATE scoped_orders SET accepted=0 WHERE invoice='B'")
            self.assertFalse(clearance(c,"B"))
            # Fees borne by SiteSee are recorded separately from customer credit.
            fee_borne=1500
            processor_deposit=148500
            posting(c,"processor","card-1","Other",processor_deposit+fee_borne,{"C":150000})
            self.assertEqual(clearance(c,"C"),{"Other hotel"})
            self.assertEqual(processor_deposit+fee_borne,150000)
    def test_03_posting_and_reversal_replay(self):
        with tx(self.path) as c:
            posting(c,"bank","p1","Group",150000,{"A":150000})
            posting(c,"bank","r1","Group",-40000,{"A":-40000})
        with tx(self.path) as c:
            posting(c,"bank","r1","Group",-40000,{"A":-40000})
            self.assertEqual(c.execute("SELECT SUM(cents) FROM allocations").fetchone()[0],110000)
            with self.assertRaises(ValueError):
                posting(c,"bank","r1","Group",-41000,{"A":-41000})
            posting(c,"bank","r2","Group",-40000,{"A":-40000})
            self.assertEqual(c.execute("SELECT SUM(cents) FROM allocations").fetchone()[0],70000)
            self.assertFalse(clearance(c,"A"))
    def test_04_ordered_advice_and_dissent(self):
        d=Docket("D2","Elise",self.i)
        with self.assertRaises(ValueError): d.advise("Daniel","approve","time-sensitive")
        with self.assertRaises(ValueError): d.advise("Elise","approve","")
        for actor in d.chain:
            d.advise(actor,"return" if actor=="Helen" else "approve","See attached evidence","Ownership mismatch" if actor=="Helen" else "")
        d.decide(FOUNDER,"return")
        self.assertEqual(d.views[1],("Helen","return","See attached evidence","Ownership mismatch"))
        digest=d.fingerprint()
        d.views[1]=("Helen","approve","See attached evidence","")
        self.assertNotEqual(d.fingerprint(),digest)
        self.assertFalse(d.authorizes(self.i))
    def test_05_founder_only_exact_authority(self):
        d=Docket("D3","David",self.i)
        with self.assertRaises(ValueError): d.decide(FOUNDER,"approve")
        for actor in d.chain: d.advise(actor,"approve","Signed terms")
        for actor in ("Daniel","Maya","Owen","Lydia"):
            with self.assertRaises(ValueError): d.decide(actor,"approve")
        d.decide(FOUNDER,"approve")
        for actor in reversed(d.chain): d.receive(actor,d.decision[2])
        self.assertTrue(d.authorizes(self.i))
        for mutate in ({"amount":125000},{"destination":"account-2"},{"beneficiary":"Other"},{"version":2},{"currency":"CAD"}):
            self.assertFalse(d.authorizes(replace(self.i,**mutate)))
    def test_06_return_chain_and_no_precedent_grant(self):
        d=Docket("D4","David",self.i)
        for actor in d.chain: d.advise(actor,"approve","Signed terms")
        d.decide(FOUNDER,"approve")
        with self.assertRaises(ValueError): d.receive("Daniel",d.decision[2])
        for actor in reversed(d.chain):
            self.assertFalse(d.authorizes(self.i))
            with self.assertRaises(ValueError): d.receive(actor,"earlier-decision")
            d.receive(actor,d.decision[2])
        self.assertTrue(d.authorizes(self.i))
        self.assertFalse(d.authorizes(replace(self.i,obligation="assignment-8/advance")))
        self.assertFalse(ready(self.i,disposition="decline").authorizes(self.i))
    def test_07_uncertain_payment_and_changed_beneficiary(self):
        revised=replace(self.i,version=2,beneficiary="New entity",destination="account-2")
        with tx(self.path) as c:
            dispatch(c,"Lydia",ready(self.i),self.i,"P1")
        with tx(self.path) as c:
            with self.assertRaises(ValueError): dispatch(c,"Lydia",ready(revised,"D5"),revised,"P2")
            confirm(c,self.i,"P1","processor/one")
            with self.assertRaises(ValueError): dispatch(c,"Lydia",ready(revised,"D5"),revised,"P2")
            self.assertEqual(c.execute("SELECT COUNT(*),SUM(cents) FROM actions WHERE status='confirmed'").fetchone(),(1,120000))
    def test_08_one_advance_and_operating_receipt(self):
        with tx(self.path) as c:
            d=ready(self.i)
            with self.assertRaises(ValueError): dispatch(c,"David",d,self.i,"P0")
            self.assertEqual(dispatch(c,"Lydia",d,self.i,"P1"),dispatch(c,"Lydia",d,self.i,"P2"))
            with self.assertRaises(ValueError): acknowledge_advance(c,"Mateo",self.i.obligation,"P1",120000)
            confirm(c,self.i,"P1","processor/one")
            confirm(c,self.i,"P1","processor/one")
            with self.assertRaises(ValueError): acknowledge_advance(c,"Mateo",self.i.obligation,"P1",160000)
            acknowledge_advance(c,"Mateo",self.i.obligation,"P1",120000)
            self.assertEqual(c.execute("SELECT COUNT(*),SUM(mateo_ack) FROM advances").fetchone(),(1,1))
    def test_09_concurrent_refund_reservations(self):
        barrier=threading.Barrier(2)
        def attempt(key):
            barrier.wait(timeout=5)
            try:
                with tx(self.path) as c: reserve(c,"paid-1",key,100000)
                return True
            except ValueError: return False
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(attempt,["r1","r2"])),[False,True])
        with tx(self.path) as c:
            self.assertEqual(available(c,"paid-1"),50000)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM actions").fetchone()[0],0)
    def test_10_partial_refund_and_return(self):
        i=replace(self.i,obligation="refund-2",amount=90000,kind="refund")
        with tx(self.path) as c:
            c.execute("INSERT INTO refunds VALUES('prior','paid-1',30000,'settled')")
            reserve(c,"paid-1",i.obligation,i.amount)
            c.execute("INSERT INTO cash_returns VALUES('paid-1','bank-reversal',-40000)")
            with self.assertRaises(ValueError): release_refund(c,"paid-1",i,ready(i))
            self.assertEqual(available(c,"paid-1",i.obligation),80000)
            c.execute("UPDATE refunds SET cents=80000 WHERE obligation=?",(i.obligation,))
            reduced=replace(i,amount=80000,version=2)
            with self.assertRaises(ValueError): release_refund(c,"paid-1",reduced,ready(i))
            release_refund(c,"paid-1",reduced,ready(reduced,"D6"))
            self.assertEqual(c.execute("SELECT COUNT(*),SUM(cents) FROM actions").fetchone(),(1,80000))
            self.assertEqual(available(c,"paid-1"),0)
    def test_11_every_calendar_day_and_quiet_day(self):
        start=date(2026,12,24)
        with tx(self.path) as c:
            with self.assertRaises(ValueError):
                dispatch_report(c,start.isoformat(),1,{"activity":0,"reconciled":True},route=("Miles","Owen","Daniel",FOUNDER))
            for offset in range(11):
                day=(start+timedelta(days=offset)).isoformat()
                facts={"activity":0,"reconciled":True,"closing_cash":150000}
                self.assertEqual(dispatch_report(c,day,1,facts),dispatch_report(c,day,1,facts))
            self.assertEqual(c.execute("SELECT COUNT(*),COUNT(DISTINCT day) FROM reports WHERE recipient=?",(FOUNDER,)).fetchone(),(11,11))
            self.assertEqual(c.execute("SELECT COUNT(*) FROM actions").fetchone()[0],0)
    def test_12_incomplete_report_and_linked_correction(self):
        day="2026-12-25"
        with tx(self.path) as c:
            with self.assertRaises(ValueError): dispatch_report(c,day,1,{"activity":0,"reconciled":False})
            f={"activity":1,"reconciled":False,"missing":"processor statement","owner":"Samuel","next_update":"2026-12-26T06:00:00-06:00","affected":"net cash"}
            dispatch_report(c,day,1,f)
            complete={"activity":1,"reconciled":True,"closing_cash":120000}
            with self.assertRaises(ValueError): dispatch_report(c,day,1,complete)
            with self.assertRaises(ValueError): dispatch_report(c,day,2,complete,prior=0)
            dispatch_report(c,day,2,complete,prior=1)
            self.assertEqual(c.execute("SELECT revision,prior,recipient FROM reports ORDER BY revision").fetchall(),[(1,None,FOUNDER),(2,1,FOUNDER)])

    def test_13_nine_central_dst_and_holidays(self):
        for day,utc_hour in [(date(2026,12,25),15),(date(2027,3,13),15),(date(2027,3,14),14),
                             (date(2027,7,4),14),(date(2027,11,6),14),(date(2027,11,7),15)]:
            with self.subTest(day=day):
                self.assertEqual(morning_due(day).hour,utc_hour)
                self.assertEqual(morning_due(day).astimezone(CENTRAL).hour,9)
        self.assertEqual(morning_due(date(2027,3,14))-morning_due(date(2027,3,13)),timedelta(hours=23))
        self.assertEqual(morning_due(date(2027,11,7))-morning_due(date(2027,11,6)),timedelta(hours=25))

    def test_14_nine_am_replay_and_late_truth(self):
        day=date(2026,12,25)
        due=morning_due(day)
        facts={"activity":0,"reconciled":True}
        with tx(self.path) as c:
            self.assertIsNone(report_tick(c,day,due-timedelta(seconds=1),facts))
            receipt=report_tick(c,day,due,facts)
            self.assertEqual(c.execute("SELECT late FROM morning_dispatch").fetchone(),(0,))
        with tx(self.path) as c:
            self.assertEqual(report_tick(c,day,due+timedelta(minutes=10),facts),receipt)
            day2=day+timedelta(days=1)
            report_tick(c,day2,morning_due(day2)+timedelta(minutes=7),facts)
            self.assertEqual(c.execute("SELECT late,count(*) FROM morning_dispatch GROUP BY late ORDER BY late").fetchall(),[(0,1),(1,1)])

    def test_15_immediate_sms_and_email_exact_copy(self):
        d=packet(self.i)
        now=datetime(2026,12,25,3,15,tzinfo=timezone.utc)
        with tx(self.path) as c:
            with self.assertRaises(ValueError): submit_request(c,d,"Daniel",now)
            link=submit_request(c,d,"Maya",now)
            send_channels(c,d,now,{"SMS":"delivered","email":"delivered"})
            self.assertEqual(c.execute("SELECT channel,actual FROM sends ORDER BY seq").fetchall(),[("SMS",now.isoformat()),("email",now.isoformat())])
            self.assertEqual(c.execute("SELECT count(distinct body),count(distinct link),count(distinct provider_ref) FROM notices").fetchone(),(1,1,2))
            self.assertEqual(c.execute("SELECT distinct link FROM notices").fetchone(),(link,))
            self.assertEqual(c.execute("SELECT count(*) FROM notices WHERE due=actual AND state='delivered'").fetchone(),(2,))
            self.assertEqual(submit_request(c,d,"Maya",now),link)
            send_channels(c,d,now,{"SMS":"delivered","email":"delivered"})
            self.assertEqual(c.execute("SELECT count(*) FROM sends").fetchone()[0],2)

    def test_16_independent_channel_failure_retry(self):
        now=datetime(2026,12,25,3,15,tzinfo=timezone.utc)
        for n,(bad,good) in enumerate((("SMS","email"),("email","SMS")),1):
            d=packet(replace(self.i,version=n))
            key=(d.id,n)
            with tx(self.path) as c:
                submit_request(c,d,"Maya",now)
                send_channels(c,d,now,{bad:"failed",good:"delivered"})
                self.assertEqual(c.execute("SELECT state FROM notices WHERE decision_id=? AND version=? AND channel=?",(*key,good)).fetchone(),("delivered",))
                retry_failed_notice(c,key,bad)
                send_channels(c,d,now+timedelta(minutes=1),{bad:"delivered"})
                self.assertEqual(c.execute("SELECT attempt,state FROM notices WHERE decision_id=? AND version=? AND channel=?",(*key,good)).fetchone(),(1,"delivered"))
                self.assertEqual(c.execute("SELECT attempt,state FROM notices WHERE decision_id=? AND version=? AND channel=?",(*key,bad)).fetchone(),(2,"delivered"))

    def test_17_uncertain_sms_across_restart(self):
        now=datetime(2026,12,25,3,15,tzinfo=timezone.utc)
        d=packet(self.i)
        key=(d.id,1)
        with tx(self.path) as c:
            submit_request(c,d,"Maya",now)
            send_channels(c,d,now,{"SMS":"uncertain","email":"delivered"})
        with tx(self.path) as c:
            self.assertEqual(c.execute("SELECT state FROM notices WHERE channel='email'").fetchone(),("delivered",))
            with self.assertRaises(ValueError): retry_failed_notice(c,key,"SMS")
            with self.assertRaises(ValueError): reconcile_notice(c,key,"SMS","wrong-provider-ref","delivered")
            send_channels(c,d,now+timedelta(minutes=1),{})
            ref=c.execute("SELECT provider_ref FROM notices WHERE channel='SMS'").fetchone()[0]
            reconcile_notice(c,key,"SMS",ref,"delivered")
            send_channels(c,d,now+timedelta(minutes=2),{})
            self.assertEqual(c.execute("SELECT count(*) FROM sends").fetchone()[0],2)
            self.assertEqual(c.execute("SELECT count(*) FROM notices WHERE state='delivered'").fetchone()[0],2)

    def test_18_founder_reply_once_and_stale_links(self):
        now=datetime(2026,12,25,3,15,tzinfo=timezone.utc)
        with tx(self.path) as c:
            d=packet(self.i)
            old=submit_request(c,d,"Maya",now)
            newer=packet(replace(self.i,version=2,amount=130000))
            link=submit_request(c,newer,"Maya",now)
            with self.assertRaises(ValueError): reply(c,FOUNDER,old,"email","R0","approve")
            with self.assertRaises(ValueError): reply(c,"Maya",link,"SMS","R0","approve")
            self.assertEqual(reply(c,FOUNDER,link,"SMS","R1","approve"),"recorded")
            # An early reply cannot cancel either mandatory initial delivery.
            send_channels(c,newer,now,{"SMS":"delivered","email":"delivered"})
            self.assertEqual(reply(c,FOUNDER,link,"email","R2","approve"),"duplicate")
            self.assertEqual(reply(c,FOUNDER,link,"email","R2","approve"),"duplicate")
            self.assertEqual(reply(c,FOUNDER,link,"email","R3","decline"),"conflict requires Founder clarification")
            self.assertEqual(c.execute("SELECT version,choice,count(*) FROM dispositions").fetchone(),(2,"approve",1))
            self.assertEqual(c.execute("SELECT count(*) FROM sends").fetchone()[0],2)

if __name__=="__main__":
    unittest.main()
