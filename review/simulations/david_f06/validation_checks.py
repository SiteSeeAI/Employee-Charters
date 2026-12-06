"""Synthetic validation paths for the David Okafor role design. No network or banking integration."""
import sqlite3
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, replace
from decimal import Decimal
from zoneinfo import ZoneInfo

def require(name, observed, expected):
    assert observed == expected, (name, observed, expected)
    print(f"PASS | {name} | {observed}")

def refund(paid, returned, reversal, retained, attempt, unresolved):
    balance = paid - returned - reversal - retained - attempt
    return balance, 0 if unresolved else max(0, balance), max(0, -balance)

@dataclass(frozen=True)
class Instruction:
    obligation: str
    installment: str
    beneficiary: str
    destination_ref: str
    amount: Decimal
    currency: str
    version: int

ADVANCE = Instruction("job-A/photography", "advance", "provider-A", "verified-account-A", Decimal(1200), "USD", 1)
FINAL = replace(ADVANCE, installment="final", amount=Decimal(1240))

def provider(request, valid_terms, eligible, authorization, unknown, receipt):
    if unknown:
        return "hold original attempt"
    if not valid_terms or not eligible:
        return "return to source"
    if request != authorization:
        return "route exact instruction to Founder"
    return "Owen confirms to Mateo" if receipt else "Lydia may submit once"

def advance_evidence(required, settled, attempt_closed, mateo_accepted):
    # Posting the observed movement and releasing fieldwork have independent recipients.
    posted = settled if settled > 0 else Decimal(0)
    field_ready = settled == required and attempt_closed and mateo_accepted
    eligible_for_fresh_request = max(required - settled, Decimal(0)) if attempt_closed else Decimal(0)
    return posted, field_ready, eligible_for_fresh_request

def schedule_receipts(original_invoice, orders, status, current_funding_clears):
    if status not in {"unknown", "settled", "no effect"}:
        raise ValueError("Unrecognized processor status")
    affected = tuple(o for o, invoice in orders if invoice == original_invoice)
    if not affected:
        return ()
    action = "hold preventable work" if status == "unknown" or not current_funding_clears else "verify remaining readiness gates"
    return ("David alerts Elise", "Elise recomputes coverage", affected, action,
            "Aaron receipts schedule", "Beatrice checks before dispatch")

def receipt_probe():
    # One settled receipt from a single-installment transfer can clear its own job once.
    db = sqlite3.connect(":memory:")
    db.execute("create table allocation(receipt text primary key, installment text, amount integer)")
    def confirm(receipt, installment, amount):
        existing = db.execute("select installment, amount from allocation where receipt=?", (receipt,)).fetchone()
        if existing:
            return "existing confirmation" if existing == (installment, amount) else "hold reused receipt"
        db.execute("insert into allocation values(?,?,?)", (receipt, installment, amount))
        return provider(replace(ADVANCE, amount=Decimal(amount)), True, True, ADVANCE, False, True)
    results = (confirm("verified-17", "job-A/advance", 1200),
               confirm("verified-17", "job-A/advance", 1200),
               confirm("verified-17", "job-B/advance", 1200))
    db.close()
    return results

def final_deadline(original_checkin, corrected_packet_received):
    # The correction receipt cannot start or restart the contractual execution clock.
    if original_checkin is None:
        return None
    if original_checkin.utcoffset() is None:
        raise ValueError("The original check-in requires a time zone")
    deadline = original_checkin.astimezone(timezone.utc) + timedelta(hours=24)
    return deadline.astimezone(ZoneInfo("America/Chicago"))

def run():
    fee = 2400
    advance = fee * Decimal("0.50")
    require("1a validated advance", provider(replace(ADVANCE, amount=advance), True, True, None, False, False), "route exact instruction to Founder")
    require("1b exact authorization", provider(replace(ADVANCE, amount=advance), True, True, ADVANCE, False, False), "Lydia may submit once")
    require("1c timeout blocks field release and retry", provider(replace(ADVANCE, amount=advance), True, True, ADVANCE, True, False), "hold original attempt")
    require("1d verified advance and unique receipt", receipt_probe(), ("Owen confirms to Mateo", "existing confirmation", "hold reused receipt"))
    require("2a missing asset and receipt",provider(FINAL,True,False,None,False,False),"return to source")
    zone = ZoneInfo("America/Chicago")
    trigger = datetime(2026,12,4,15,20,tzinfo=zone)
    require("2b original deadline unchanged after correction", (final_deadline(trigger, trigger + timedelta(hours=21)).isoformat(), final_deadline(None, trigger)), ("2026-12-05T15:20:00-06:00", None))
    require("2c advance approval cannot pay final",provider(FINAL,True,True,ADVANCE,False,False),"route exact instruction to Founder")
    require("2d corrected final and new exact authority",provider(FINAL,True,True,FINAL,False,False),"Lydia may submit once")
    for label,charge,settled,unknown,expected in [
        ("3a unknown $900",0,0,True,(800,0,0)),("3b definitive no effect",0,0,False,(800,800,0)),
        ("3c supported $100 retention",100,0,False,(700,700,0)),("3d full $900 settled",0,900,False,(-100,0,100)),
        ("3e $500 settled and attempt closed",0,500,False,(300,300,0)),
        ("3f $500 settled with remainder uncertain",0,500,True,(300,0,0))]:
        require(label, refund(1500,300,400,charge,settled,unknown),expected)
    for label, change in [
        ("obligation", {"obligation":"job-B/photography"}),
        ("same-dollar final installment", {"installment":"final"}),
        ("beneficiary", {"beneficiary":"provider-B"}),
        ("different verified account with same displayed suffix", {"destination_ref":"verified-account-B"}),
        ("currency", {"currency":"CAD"}), ("version", {"version":2}), ("amount", {"amount":Decimal(1201)})]:
        require("Reject stale authority: "+label, provider(replace(ADVANCE, **change),True,True,ADVANCE,False,False),
                "route exact instruction to Founder")
    for label, start, expected in [
        ("spring forward",(2027,3,13),"2027-03-14T16:20:00-05:00"),
        ("fall back",(2027,11,6),"2027-11-07T14:20:00-06:00")]:
        checkin = datetime(*start,15,20,tzinfo=zone)
        due = final_deadline(checkin,None)
        require("24 elapsed hours: "+label,(due.isoformat(),due.timestamp()-checkin.timestamp()),(expected,86400))
    require("Partial final result: post $1,100, keep hold, validate $100",
            advance_evidence(1200,1100,True,True),(1100,False,100))
    require("Partial unresolved result: no replacement available",
            advance_evidence(1200,1100,False,True),(1100,False,0))
    require("Mateo pending: full payment posts and fieldwork waits",
            advance_evidence(1200,1200,True,False),(1200,False,0))
    require("Mateo receipts full advance: payment gate clears",
            advance_evidence(1200,1200,True,True),(1200,True,0))
    orders=[("shoot-A","invoice-a"),("shoot-B","invoice-b")]
    for status,coverage,expected_action in [("unknown",True,"hold preventable work"),
            ("settled",False,"hold preventable work"),("no effect",True,"verify remaining readiness gates")]:
        require("Refund against active deposit: "+status,schedule_receipts("invoice-a",orders,status,coverage),
                ("David alerts Elise","Elise recomputes coverage",("shoot-A",),expected_action,
                 "Aaron receipts schedule","Beatrice checks before dispatch"))
if __name__ == "__main__":
    run()
