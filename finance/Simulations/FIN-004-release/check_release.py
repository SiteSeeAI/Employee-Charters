"""Deterministic design exercise. SQLite is the local register. The provider is a test double."""
import sqlite3
from contextlib import closing

class Provider:
    def __init__(self):
        self.accepted = {}
        self.submissions = 0

    def submit(self, notice, concurrent_change=None):
        self.submissions += 1
        self.accepted[notice] = 'provider-' + notice
        if concurrent_change:
            concurrent_change()
            raise TimeoutError('Provider accepted, response unavailable')
        return self.accepted[notice]

def release(db, provider, notice, expected_version, during_submit=None):
    row = db.execute('select status from notice where id=?', (notice,)).fetchone()
    if row[0] == 'in_flight':
        if notice in provider.accepted:
            db.execute("update notice set status='sent', reference=? where id=?", (provider.accepted[notice], notice))
            db.commit()
            return 'reconciled_existing_submission'
        return 'await_provider_evidence'
    if row[0] != 'queued':
        return row[0]
    with db:
        success = db.execute("""
            update notice set status='in_flight'
            where id=? and status='queued' and exists (
                select 1 from invoice join feed on feed.id=invoice.source
                where invoice.id=notice.invoice and invoice.ver=? and invoice.due>0 and feed.healthy=1
            )""", (notice, expected_version)).rowcount
    if not success:
        return 'hold_and_recheck'
    try:
        reference = provider.submit(notice, during_submit)
    except TimeoutError:
        return 'uncertain'
    with db:
        db.execute("update notice set status='sent', reference=? where id=?", (reference, notice))
    return 'sent'

def setup(db):
    db.executescript("""
    create table feed(id text primary key, healthy integer);
    create table invoice(id text primary key, source text, ver integer, due integer);
    create table notice(id text primary key, invoice text, status text, reference text);
    insert into feed values ('A',1), ('B',1);
    insert into invoice values ('hotel-1','A',1,15000), ('hotel-2','B',1,20000);
    insert into notice values ('N1','hotel-1','queued',NULL), ('N2','hotel-2','queued',NULL);
    """)

with closing(sqlite3.connect(':memory:')) as db:
    setup(db)
    p = Provider()
    db.execute("update feed set healthy=0 where id='A'")
    assert release(db, p, 'N1', 1) == 'hold_and_recheck'
    assert p.submissions == 0
    assert release(db, p, 'N2', 1) == 'sent'
    db.execute("update invoice set due=0,ver=2 where id='hotel-1'")
    db.execute("update feed set healthy=1 where id='A'")
    assert release(db, p, 'N1', 1) == 'hold_and_recheck'
    assert set(p.accepted) == {'N2'}
    print('PASS 1. Feed gap held hotel 1. Independent hotel 2 continued. Later settlement blocked the stale claim.')

with closing(sqlite3.connect(':memory:')) as db:
    setup(db)
    p = Provider()
    def post_payment():
        with db:
            db.execute("update invoice set due=0,ver=2 where id='hotel-1'")
    assert release(db, p, 'N1', 1, post_payment) == 'uncertain'
    assert release(db, p, 'N1', 1) == 'reconciled_existing_submission'
    assert release(db, p, 'N1', 2) == 'sent'
    assert p.submissions == 1
    assert db.execute("select reference from notice where id='N1'").fetchone()[0] == 'provider-N1'
    assert db.execute("select due from invoice where id='hotel-1'").fetchone()[0] == 0
    print('PASS 2. Payment posted after provider acceptance. Unknown result reconciled to one sent notice. Zero resends.')
