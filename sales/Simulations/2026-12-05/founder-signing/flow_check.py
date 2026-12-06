"""Reference integration with synthetic provider, carrier acceptance, and handset delivery."""
from tempfile import TemporaryDirectory
from threading import RLock
from pathlib import Path
from engine import Engine

class SigningService:
    def __init__(self):
        self.lock = RLock()
        self.routes = {}
    def publish(self, agreement, version, envelope, signed=False):
        with self.lock:
            self.routes[agreement] = dict(agreement=agreement, version=version,
                envelope=envelope, signer="Founder", customer_signed=True, signed=signed,
                active=True, link=f"https://sign.example/{envelope}/founder")
    def current(self, agreement):
        with self.lock:
            return dict(self.routes[agreement])
    def actionable(self, agreement, link):
        route = self.current(agreement)
        return route["active"] and not route["signed"] and route["link"] == link

class Carrier:
    def __init__(self):
        self.accepted = {}
        self.inbox = []
    def send_if_current(self, job, view, provider):
        # Local model only: signer state and acceptance use a single lock.
        with provider.lock:
            if job["key"] in self.accepted:
                return "sent"
            if provider.current(job["agreement"]) != view:
                return "suppressed"
            self.accepted[job["key"]] = job["link"]
            return "sent"
    def deliver(self, key):
        self.inbox.append(self.accepted[key])

def drive(db):
    a = "A17"
    p, g = SigningService(), Carrier()
    def event(i, kind, time, **details):
        Engine(db).handle(dict(id=i,type=kind,subject=a,time="2026-12-05T"+time+"-06:00",**details))
    def drain():
        return list(Engine(db).dispatch_pending(p, g).values())
    p.publish(a,"v3","A17-original")
    event("start","customer_signed","09:00:00",version="v3",envelope="A17-original")
    assert drain()==["sent"]
    original_key=next(iter(g.accepted))
    event("due","tick","10:00:00")
    p.publish(a,"v3","A17-original",signed=True)  # callback has not reached the local engine
    assert drain()==["suppressed"]
    event("next","tick","11:00:00")  # another v3 job pending when provider switches to v4
    p.publish(a,"v4","A17-revised")
    event("clear","replacement_cleared","11:00:01",prior_version="v3",prior_envelope="A17-original",
          version="v4",envelope="A17-revised",clearance_receipt="monica-44",withdrawal_receipt="void-77")
    event("new","customer_signed","11:01:00",version="v4",envelope="A17-revised")
    assert drain()==["suppressed","sent"]
    assert drain()==[] and len(g.accepted)==2
    g.deliver(original_key)  # accepted at 09:00 but reaches the handset after v4 exists
    assert not p.actionable(a,g.inbox[-1])
    assert p.actionable(a,list(g.accepted.values())[-1])
    print("Delayed signature: zero reminder submissions. Pending v3 blocked. Cleared v4 sent once. Previously accepted v3 SMS arrived late; mock provider rejected its link.")
if __name__=="__main__":
    with TemporaryDirectory() as tmp: drive(Path(tmp)/"queue.sqlite")
