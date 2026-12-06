"""Synthetic validation paths for the David Okafor role design. No network or banking integration."""
import sqlite3
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

def require(name, observed, expected):
    assert observed == expected, (name, observed, expected)
    print(f"PASS | {name} | {observed}")

def refund(paid, returned, reversal, retained, attempt, unresolved):
    balance = paid - returned - reversal - retained - attempt
    return balance, 0 if unresolved else max(0, balance), max(0, -balance)

def provider(amount, valid_terms, eligible, authorized, unknown, receipt):
    if not valid_terms or not eligible:
        return "return to source"
    if unknown:
        return "hold original attempt"
    if authorized != amount:
        return "route exact amount to Founder"
    return "Owen confirms to Mateo" if receipt else "Lydia may submit once"

def receipt_probe():
    # One settled receipt from a single-installment transfer can clear its own job once.
    db = sqlite3.connect(":memory:")
    db.execute("create table allocation(receipt text primary key, installment text, amount integer)")
    def confirm(receipt, installment, amount):
        existing = db.execute("select installment, amount from allocation where receipt=?", (receipt,)).fetchone()
        if existing:
            return "existing confirmation" if existing == (installment, amount) else "hold reused receipt"
        db.execute("insert into allocation values(?,?,?)", (receipt, installment, amount))
        return provider(amount, True, True, 1200, False, True)
    results = (confirm("verified-17", "job-A/advance", 1200),
               confirm("verified-17", "job-A/advance", 1200),
               confirm("verified-17", "job-B/advance", 1200))
    db.close()
    return results

def final_deadline(original_checkin, corrected_packet_received):
    # The correction receipt cannot start or restart the contractual execution clock.
    if original_checkin is None:
        return None
    return original_checkin + timedelta(hours=24)

def run():
    fee = 2400
    advance = fee * Decimal("0.50")
    require("1a validated advance", provider(advance, True, True, None, False, False), "route exact amount to Founder")
    require("1b exact authorization", provider(advance, True, True, 1200, False, False), "Lydia may submit once")
    require("1c timeout blocks field release and retry", provider(advance, True, True, 1200, True, False), "hold original attempt")
    require("1d verified advance and unique receipt", receipt_probe(), ("Owen confirms to Mateo", "existing confirmation", "hold reused receipt"))
    require("2a missing asset and receipt",provider(1240,True,False,None,False,False),"return to source")
    zone = ZoneInfo("America/Chicago")
    trigger = datetime(2026,12,4,15,20,tzinfo=zone)
    require("2b original deadline unchanged after correction", (final_deadline(trigger, trigger + timedelta(hours=21)).isoformat(), final_deadline(None, trigger)), ("2026-12-05T15:20:00-06:00", None))
    require("2c advance approval cannot pay final",provider(1240,True,True,1200,False,False),"route exact amount to Founder")
    require("2d corrected final and new exact authority",provider(1240,True,True,1240,False,False),"Lydia may submit once")
    for label,charge,settled,unknown,expected in [
        ("3a unknown $900",0,0,True,(800,0,0)),("3b definitive no effect",0,0,False,(800,800,0)),
        ("3c supported $100 retention",100,0,False,(700,700,0)),("3d full $900 settled",0,900,False,(-100,0,100)),
        ("3e $500 settled and attempt closed",0,500,False,(300,300,0)),
        ("3f $500 settled with remainder uncertain",0,500,True,(300,0,0))]:
        require(label, refund(1500,300,400,charge,settled,unknown),expected)
if __name__ == "__main__":
    run()
