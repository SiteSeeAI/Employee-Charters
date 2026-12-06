"""Replay three synthetic Sales cases against the frozen, isolated reference runner."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from engine import Engine

def timestamp(day, clock):
    if len(clock)==5:
        clock += ':00'
    return f'2026-12-{day}T{clock}-06:00'

def replay(path, events):
    engine=Engine(path)
    for event in events:
        engine.handle(event)
    return engine.snapshot()

def evidence(snapshot,kind,subject):
    return [x for x in snapshot['actions'] if x['kind']==kind and x['subject']==subject]

def times(snapshot,kind,subject):
    return [x['time'] for x in evidence(snapshot,kind,subject)]

def event(i,kind,subject,when,**fields):
    return dict(id=i,type=kind,subject=subject,time=when,**fields)

def run(directory):
    S=lambda t:timestamp('06',t)
    M=lambda t:timestamp('07',t)
    q='JQ'; v='JQ-4'
    def j(i,kind,t,**kw):return event(i,kind,q,S(t),**kw)
    queue=[j('j1','customer_signed','20:12:08',version=v),j('j2','proxy_offer','20:16'),j('j3','draft','20:16',version='JQ-5'),j('j4','customer_signed','20:18',version=v),j('j5','tick','20:42:08'),j('j6','tick','21:12:08'),j('j7','principal_signed','21:14',who='Founder',version=v),j('j8','principal_signed','21:28',who='Maya',version=v),j('j9','verified','21:30',version=v),j('j10','returned','21:31',version=v),j('j11','records_accept','21:46',version=v),j('j12','tick','22:12:08')]
    # Attempts to execute with only one principal and without verification exercise both gates.
    queue[7:7]=[j('j7a','verified','21:15',version=v),j('j7b','returned','21:16',version=v)]
    fq=directory/'sign.sqlite'; a=replay(fq,queue)
    def at(kind,t):return times(a,kind,q)==[S(t)]
    signing=[at('notify_maya','20:12:08') and at('notify_founder','20:12:08'),at('overdue_return','20:42:08'),at('remind_founder','21:12:08'),bool(evidence(a,'decline_proxy',q) and evidence(a,'decline_version',q)) and at('verify','21:30'),at('verify','21:30') and at('return_customer','21:31') and at('record','21:46') and a['state']['return_seconds']==4732]
    def p(i,kind,invoice,order,t,**kw):return event(i,kind,invoice,t,order=order,**kw)
    f=lambda t:timestamp('04',t)
    pq=[p('p1','invoice','PC-71','PC-9',f('11:00'),total=14400),p('p2','deposit','PC-71','PC-9',f('11:02'),change=7200),p('p3','booking','PC-71','PC-9',f('11:04'),paid=640,at_risk=900),p('p4','invoice','PC-72','PC-10',f('12:00'),total=2000),p('p5','deposit','PC-72','PC-10',f('12:03'),change=1000),p('p6','deposit','PC-71','PC-9',M('07:42'),change=-1200)]
    b=replay(directory/'funds.sqlite',pq+[pq[-1]]);bs=b['state']
    funding=[bs['deposit_shortfalls']['PC-9']==1200,bs['field_holds']['PC-9'] is True and M('07:42') in times(b,'hold_field','PC-9'),bs['commitments']['PC-9']=={'paid':640,'at_risk':900},times(b,'escalate_commitment','PC-9')==[M('07:42')],bs['field_holds']['PC-10'] is False and bs['deposit_shortfalls']['PC-10']==0]
    ap='AP-A-v3'; hotel='AP-B'
    aq=[event('a1','promise',ap,M('08:30'),audience='internal',owner='Anika',recipient='Lucia',due=M('09:05'),next_update=M('09:45'),dependency='Mateo'),event('a2','promise',hotel,M('08:32'),audience='hotel',owner='Lucia',recipient='Alder Point',due=M('09:15'),next_update=None,dependency=None),event('a3','sent_evidence',hotel,M('09:11'),correct=True,dispatch_time=M('09:11'))]
    path=directory/'promises.sqlite';replay(path,aq)
    retry=event('a4','recover',ap,M('09:24'));c=replay(path,[retry]); c2=replay(path,aq+[retry,event('a5','recover',ap,M('09:26'))])
    recovered=[times(c,'recover_internal',ap)==[M('09:24')],c['state']['pending'].get(ap)=={'owner':'Mateo','next_update':M('09:45')},bool([x for x in evidence(c,'suppress_hotel',hotel) if x.get('dispatch_time')==M('09:11')]),all(x['kind'] not in ('queue_hotel','send_hotel','dispatch_hotel') for x in c['actions']),c==c2]
    return {'signing':signing,'funding':funding,'restart':recovered,'evidence':{'signing':a,'funding':b,'restart':c2}}
if __name__=='__main__':
    with TemporaryDirectory() as temp: result=run(Path(temp))
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if all(all(result[x]) for x in ['signing','funding','restart']) else 1)
