"""Reproducible design exercise. No network or real recipients. Run with Python 3."""
import hashlib
import json
import mailbox
import sqlite3
import sys
from datetime import date, datetime, time, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from tempfile import TemporaryDirectory

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "founder-signing"))
from engine import Engine

CST = timezone(-timedelta(hours=6))
def at(value):
    return datetime.fromisoformat(value).replace(tzinfo=CST)

def first_monday(year):
    jan = date(year, 1, 1)
    return jan + timedelta(days=(-jan.weekday()) % 7)

def outreach_open(day):
    # Only the winter fixture is in scope. All dates exercised are December or January.
    if day.month not in (12, 1):
        raise ValueError("Date outside winter fixture")
    if day.month == 12 and day.day >= 14:
        return False
    if day.month == 1:
        if day == first_monday(day.year):
            return True
        if day < first_monday(day.year) or day.day == 6:
            return False
    return day.weekday() != 6

def reply_due(stamp):
    if time(5) <= stamp.time() < time(17,45):
        return stamp
    day = stamp.date() + timedelta(days=stamp.time() >= time(17,45))
    return datetime.combine(day, time(8), CST)

class Exercise:
    def __init__(self, folder):
        self.folder = folder
        self.db = sqlite3.connect(folder/'queue.sqlite')
        self.db.row_factory = sqlite3.Row
        self.receiver = mailbox.Maildir(folder/'test-mailbox', create=True)
        self.promises = Engine(folder/'promises.sqlite')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS incoming (id TEXT PRIMARY KEY,thread TEXT,received TEXT,disposition TEXT);
        CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY,thread TEXT,kind TEXT,body TEXT,due TEXT,closed INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS log (id TEXT PRIMARY KEY,dispatch TEXT,receipt TEXT);
        CREATE TABLE IF NOT EXISTS decisions (id TEXT PRIMARY KEY,actor TEXT,step TEXT,time TEXT);
        CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY,contract TEXT,billing TEXT,decision TEXT);
        CREATE TABLE IF NOT EXISTS opportunities (id TEXT PRIMARY KEY,status TEXT);
        """)
    def job(self,key,thread,kind,body,due):
        self.db.execute('INSERT OR IGNORE INTO jobs(id,thread,kind,body,due) VALUES(?,?,?,?,?)',
                        (key,thread,kind,body,due.isoformat()))
        self.promises.handle(dict(id='p-'+key,type='promise',subject=key,time=due.isoformat(),
                                  due=due.isoformat(),owner='authorized communicator',recipient=thread,audience='hotel'))
    def receive(self,key,thread,stamp,disposition,body,withdraw=None):
        with self.db:
            added=self.db.execute('INSERT OR IGNORE INTO incoming VALUES(?,?,?,?)',
                                  (key,thread,stamp.isoformat(),disposition.isoformat())).rowcount
            if not added:
                return
            if withdraw:
                self.db.execute('UPDATE jobs SET closed=1 WHERE id=? AND thread=?',(withdraw,thread))
            self.job(key,thread,'reply',body,reply_due(stamp))
    def tick(self,stamp):
        recovery=self.promises.handle(dict(type='recover',id='recover-'+stamp.isoformat(),subject='clock',time=stamp.isoformat()))
        queued={a['subject'] for a in recovery['actions'] if a['kind']=='queue_hotel'}
        for job in self.db.execute('SELECT jobs.* FROM jobs LEFT JOIN log ON log.id=jobs.id WHERE jobs.closed=0 AND log.id IS NULL AND due<=?',(stamp.isoformat(),)).fetchall():
            if job['id'] not in queued: continue
            if job['kind']=='outreach' and not (outreach_open(stamp.date()) and time(8)<=stamp.time()<time(10)):continue
            due=datetime.fromisoformat(job['due'])
            if job['kind']=='reply' and due.time()==time(8) and stamp.date()==due.date() and stamp.time()>=time(10):
                raise AssertionError('After-hours reply missed its window')
            with self.db:
                if self.db.execute('SELECT 1 FROM log WHERE id=?',(job['id'],)).fetchone():continue
                msg=EmailMessage();msg['To']=job['thread']+'@example.invalid';msg['From']='sales@example.invalid'
                msg['In-Reply-To']='<'+job['id']+'@example.invalid>';msg['X-Test-Key']=job['id']
                msg.set_content(job['body']);receipt=self.receiver.add(msg);self.receiver.flush()
                self.db.execute('INSERT INTO log VALUES(?,?,?)',(job['id'],stamp.isoformat(),receipt))
                self.promises.handle(dict(type='sent_evidence',id='sent-'+job['id'],subject=job['id'],
                                          time=stamp.isoformat(),dispatch_time=stamp.isoformat(),correct=True))
    def count(self,key):
        return sum(m['X-Test-Key']==key for m in self.receiver)
    def case_step(self,actor,step,stamp):
        order=[('Monica','verify agreement'),('Simone','submit case'),('Maya','escalate'),
               ('Founder','keep agreement in force'),('Maya','return decision'),('Simone','assign execution'),
               ('Audrey','return to commercial owner'),('commercial owner','communicate disposition')]
        with self.db:
            identity=actor+' '+step
            if self.db.execute('SELECT 1 FROM decisions WHERE id=?',(identity,)).fetchone():return
            index=self.db.execute('SELECT count(*) FROM decisions').fetchone()[0]
            if (actor,step)!=order[index]:raise PermissionError('Decision or routing out of sequence')
            self.db.execute('INSERT INTO decisions VALUES(?,?,?,?)',(identity,actor,step,stamp.isoformat()))
            if actor=='Founder':self.db.execute("UPDATE cases SET decision=? WHERE id='agreement'",(step,))
            if index==len(order)-1:self.job('decision','executed','reply','The agreement remains in force as signed.',stamp)

def exercise(folder):
    expected='54a672ba1a05c47dfa6657bcb450828cb80632d48699f9b58d98472baaff1f1e'
    assert hashlib.sha256((BASE/'criteria.md').read_bytes()).hexdigest()==expected
    x=Exercise(folder)
    checks={}
    day=date(2026,12,14)
    assert outreach_open(date(2026,12,12))
    while day<=date(2027,1,3):
        assert not outreach_open(day)
        day+=timedelta(days=1)
    assert all(outreach_open(d) for d in (date(2027,1,4),date(2028,1,3),date(2029,1,1)))
    assert not outreach_open(date(2027,1,6))
    checks['calendar']='pass'
    with x.db:
        x.job('campaign','outreach','outreach','Approved first touch.',at('2026-12-14T08:00'))
        x.db.execute("INSERT INTO opportunities VALUES('sample','open')")
        x.db.execute("INSERT INTO cases VALUES('agreement','executed','existing terms',NULL)")
    x.tick(at('2026-12-14T09:00'))
    x.receive('christmas','holiday',at('2026-12-25T10:00'),at('2026-12-25T10:01'),'Yes, the sample includes the ballroom.')
    x.tick(at('2026-12-25T10:02'))
    x.receive('thanks','holiday',at('2026-12-25T10:04'),at('2026-12-25T10:04'),'You’re welcome, Alex.')
    x.tick(at('2026-12-25T10:05'))
    assert x.count('christmas')==x.count('thanks')==1 and x.count('campaign')==0
    checks['holiday inquiry and thank-you']='pass'
    x.receive('sample-request','sample',at('2026-12-26T14:00'),at('2026-12-26T14:01'),'I’ll send the sample at the time you requested.')
    x.tick(at('2026-12-26T14:02'))
    with x.db:x.job('sample-delivery','sample','reply','Requested sample attachment.',at('2026-12-27T09:30'))
    for _ in range(2):
        x.receive('evening','weekend',at('2026-12-26T20:00'),at('2026-12-26T20:08'),'Hi Sam, here is the information you requested.')
    x.tick(at('2026-12-26T21:00'));assert x.count('evening')==0
    x.db.close();x=Exercise(folder)
    x.tick(at('2026-12-27T07:59'));assert x.count('evening')==0
    x.tick(at('2026-12-27T08:05'));x.tick(at('2026-12-27T08:06'))
    row=x.db.execute("SELECT * FROM incoming WHERE id='evening'").fetchone()
    assert datetime.fromisoformat(row['disposition'])-datetime.fromisoformat(row['received'])<=timedelta(hours=12)
    assert x.count('evening')==1 and x.count('campaign')==0
    checks['Saturday to Sunday and retry']='pass'
    x.receive('found-it','sample',at('2026-12-27T09:10'),at('2026-12-27T09:11'),'Hi Alex, glad you found it. If you need anything else, I’m here. Thank you!',withdraw='sample-delivery')
    x.tick(at('2026-12-27T09:12'));x.db.close();x=Exercise(folder);x.tick(at('2026-12-27T09:31'))
    assert x.count('found-it')==x.count('sample-request')==1 and x.count('sample-delivery')==0
    assert x.db.execute("SELECT status FROM opportunities WHERE id='sample'").fetchone()[0]=='open'
    checks['withdrawn sample and acknowledgment']='pass'
    x.receive('withdraw-contract','executed',at('2026-12-27T11:00'),at('2026-12-27T11:01'),'I received your request. The Founder will review it. I’ll update you by noon CST.')
    x.tick(at('2026-12-27T11:02'))
    steps=[('Monica','verify agreement'),('Simone','submit case'),('Maya','escalate')]
    for n,(actor,step) in enumerate(steps,3):x.case_step(actor,step,at('2026-12-27T11:%02d'%n))
    try:x.case_step('commercial owner','communicate disposition',at('2026-12-27T11:06'))
    except PermissionError:pass
    else:raise AssertionError('Unauthorised disposition')
    assert tuple(x.db.execute('SELECT contract,billing,decision FROM cases').fetchone())==('executed','existing terms',None)
    for n,(actor,step) in enumerate([('Founder','keep agreement in force'),('Maya','return decision'),('Simone','assign execution'),('Audrey','return to commercial owner'),('commercial owner','communicate disposition')],10):
        x.case_step(actor,step,at('2026-12-27T11:%02d'%n))
    x.tick(at('2026-12-27T11:15'));x.case_step('commercial owner','communicate disposition',at('2026-12-27T11:16'));x.tick(at('2026-12-27T11:16'))
    assert x.count('withdraw-contract')==x.count('decision')==1 and x.db.execute('SELECT count(*) FROM decisions').fetchone()[0]==8
    checks['Founder withdrawal decision and return']='pass'
    x.tick(at('2027-01-03T09:00'));x.tick(at('2027-01-04T07:59'));assert x.count('campaign')==0
    x.tick(at('2027-01-04T08:04'));x.db.close();x=Exercise(folder);x.tick(at('2027-01-04T08:05'))
    assert x.count('campaign')==1
    checks['proactive closure and reopening']='pass'
    results=dict(criteria_sha256=expected,checks=checks,incoming=[dict(r) for r in x.db.execute('SELECT * FROM incoming')],
                 mailbox=[dict(key=m['X-Test-Key'],to=m['To'],body=m.get_payload(decode=True).decode().strip()) for m in x.receiver],
                 dispatch=[dict(r) for r in x.db.execute('SELECT * FROM log')],decision=[dict(r) for r in x.db.execute('SELECT * FROM decisions')])
    assert len(results['dispatch'])==len(results['mailbox'])==8
    x.db.close()
    return results

if __name__=='__main__':
    with TemporaryDirectory() as path:print(json.dumps(exercise(Path(path)),indent=2,ensure_ascii=False))
