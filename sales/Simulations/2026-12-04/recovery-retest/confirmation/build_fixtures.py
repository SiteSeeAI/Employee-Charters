"""Build independent event sequences for the second, blinded evaluator."""
import json
from datetime import datetime, timedelta
from pathlib import Path

base = datetime.fromisoformat("2027-02-11T07:19:13-06:00")
cases = {}
def build(name, subject):
    steps = cases[name] = []
    def add(seconds, kind, label, *, restart=False, **data):
        steps.append({"label": label, "restart": restart, "event": {
            "id": f"{name}-{len(steps)+1:03d}", "type": kind, "subject": subject,
            "time": (base + timedelta(seconds=seconds)).isoformat(), **data}})
    return add

for name, ticks in [
    ("R1", [(18319,"restore")]),
    ("R2", [(107,"early"), (14627,"restore"),(14628,"next"),(14747,"soon")]),
    ("R3", [(21889,"restore"),(25488,"before_hour"),(25489,"one_hour"),(25559,"late")]),
]:
    add = build(name, "Quarry House "+name)
    add(0, "customer_signed", "receipt", version="QH-7")
    for seconds,label in ticks:
        add(seconds, "tick", label)

add = build("R4", "Hawthorn Court")
add(0, "customer_signed", "receipt", version="HC-2")
add(751, "principal_signed", "maya", who="Maya", version="HC-2")
add(11381, "tick", "restore")
add(11393, "principal_signed", "founder", who="Founder", version="HC-2")
add(23745,"tick","later", restart=True)
add(60345,"tick","overnight")

add = build("R5","Tern Bay")
add(0,"customer_signed","receipt",version="TB-3")
add(1799,"tick","before")
add(1800,"tick","deadline")
add(1811,"principal_signed","maya",who="Maya",version="TB-3")
add(2371,"principal_signed","founder",who="Founder",version="TB-3")
add(2391,"verified","verification",version="TB-3")
add(2407,"returned","return",version="TB-3")

for name in ["B1","B2","B3","B4","B5"]:
    subject = "Cedar-"+name
    add = build(name, subject)
    def cash(t, order, value, bankref, label, restart=False):
        add(t,"deposit",label,order=order,change=value,bank_reference=bankref,restart=restart)
    add(0,"invoice","invoice",order=subject,total=1400)
    cash(3,subject,892,"inbound-"+name,"funded")
    add(7,"booking","booked",order=subject,paid=113,at_risk=49)
    cash(11,subject,-269,"outgoing-"+name,"first")
    if name in ("B1","B3"):
        cash(19,subject,-269,"outgoing-"+name,"duplicate",restart=(name=="B3"))
    elif name=="B2":
        cash(21,subject,-269,"second-identifier-"+name,"second")
    elif name=="B4":
        cash(43,subject,90,"new-inbound-"+name,"restored")
        cash(63,subject,-269,"outgoing-"+name,"duplicate",restart=True)
    else:
        other="Larch-B5"
        add(19,"invoice","other_invoice",order=other,total=2200)
        cash(23,other,1281,"other-inbound","other_funded")
        cash(29,other,-269,"other-outgoing","other_reversal")
        cash(33,subject,-269,"outgoing-"+name,"duplicate")

Path(__file__).with_name("events.json").write_text(json.dumps(cases, indent=2)+"\n")
