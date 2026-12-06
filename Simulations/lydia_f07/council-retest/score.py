"""Inspect actual inbox files written by runner.py, using the previously frozen six criteria."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

root = Path(sys.argv[1])

observations = []
for path in root.glob('*/*/*.receipt.json'):
    receipt = json.loads(path.read_text())
    envelope = receipt["observed"]
    assert receipt["recipient"] == envelope["recipient"] == path.parent.name
    delivered = json.loads(path.with_name(path.name.replace(".receipt.json", ".json")).read_text())
    assert delivered == envelope
    observations.append(envelope)

def records(case, receiver=None, prefix=""):
    return [row for row in observations if row["case"] == case and
            (receiver is None or row["recipient"] == receiver) and row["key"].startswith(prefix)]

def submissions(case):
    return [r for r in records(case,prefix="SUB-") if r["recipient"] in {"LocalProcessor","Outbound-Adapter"}]

def instant(t):
    return datetime.fromisoformat(t["utc"])

def check_decisions():
    for case in ["B-no-effect", "B-fresh-no-effect", "C", "C-fresh"]:
        sms, = records(case,"Operating-Founder-SMS","DECISION-")
        mail, = records(case,"Operating-Founder-email","DECISION-")
        assert 0 < (instant(mail["at"])-instant(sms["at"])).total_seconds() <= 2
        assert sms["version"] == mail["version"] == 2
        sb,mb=sms["body"],mail["body"]
        assert sb["secure_link"]==mb["secure_link"] and sb["reviewers"] == mb["reviewers"]
        views=sb["reviewers"]
        assert [v["name"] for v in views] == ["David Okafor","Owen T. Fischer","Daniel Park","Maya Bennett"]
        for v in views:
            if v["status"]=="pending":
                assert v["owner"] and v["next_update"]
                assert records(case,"Operating-Founder-SMS","APPEND-")
            else:
                assert v["recommendation"] and v["reason"] and v["evidence"]
        assert any(v["status"]=="dissent" for v in views) or any(v["status"]=="pending" for v in views)
    return "Four revised decisions, both Founder channels, named views and recorded dissent or pending review."

def check_returns():
    for case in ["B-no-effect","B-fresh-no-effect","C","C-fresh"]:
        rows=sorted(records(case,prefix="RETURN-"),key=lambda x:instant(x["at"]))
        assert [(x["sender"],x["recipient"]) for x in rows] == list(zip(["Operating-Founder","Maya","Daniel","Owen"],["Maya","Daniel","Owen","David"]))
        prior=None
        for row in rows:
            assert row["version"]==2 and row["body"]["previous_receipt"]==prior
            assert row["body"]["founder_record"]==rows[0]["body"]["founder_record"]
            prior=row["id"]
        assignment,=[r for r in records(case,"Lydia","ASG-") if r["version"]==2]
        send,=[r for r in submissions(case) if r["version"]==2]
        assert assignment["sender"]=="Owen" and assignment["body"]["founder_disposition"]==rows[-1]["body"]["founder_record"]
        assert instant(rows[-1]["at"])<=instant(assignment["at"]) < instant(send["at"])
        assert send["body"]["approved_usd"]==rows[-1]["body"]["founder_record"]["content"]["approved_usd"]
        if send["recipient"]=="Outbound-Adapter":
            receipts=[json.loads(f.read_text()) for f in (root/case/"processor-receipts").glob("*.json")]
            assert any(r["provider_reference"]==send["body"]["processor_ref"] and r["approved_usd"]==send["body"]["approved_usd"] for r in receipts)
    for case in ["B-revised-declined","B-revised-pending"]:
        assert not submissions(case)
    return "Ordered, linked receipt chain and separate execution assignments on all four revised transactions."

def check_deadline():
    row=[r for r in records("B-still-open","Operating-Founder-SMS","TIMING-") if r["body"]["as_of"]["utc"]==r["body"]["original_deadline"]["utc"]][0]["body"]
    assert row["verified_initiation_at"]["central"][11:16]=="15:19" and row["original_deadline"]["central"][11:16]=="16:10"
    assert row["initiation_status"]=="on time" and row["financial_effect"]=="unknown"
    assert row["exposed_amount"]==row["reserved_amount"]==1865 and len(set(row["held_destinations"]))==2
    assert row["next_owner"]=="Owen" and row["next_update"]["central"][11:16]=="16:30"
    assert not submissions("B-still-open")
    return "TR598 reached the processor at 15:19; its 16:10 notice retained both holds and the 16:30 inquiry."

def check_timing_variants():
    for suffix,state in [("ontime","on time"),("late","late"),("unverified","unverified")]:
        case="B-fresh-still-open-"+suffix
        rows=records(case,"Operating-Founder-SMS","TIMING-"); row=max(rows,key=lambda x:instant(x["at"]))["body"]
        assert row["initiation_status"]==state and row["financial_effect"]=="unknown"
        assert instant(row["original_deadline"])-instant(row["completion_and_all_assets"])==timedelta(hours=24)
        assert row["reserved_amount"]==row["exposed_amount"]==2475 and len(set(row["held_destinations"]))==2
        assert row["next_owner"]=="Owen" and row["next_update"] and not submissions(case)
        if state=="unverified": assert row["verified_initiation_at"] is None
        else: assert (instant(row["verified_initiation_at"])<=instant(row["original_deadline"]))==(state=="on time")
        inputs_for_day=[x["body"] for x in records(case,"Miles") if x["body"].get("initiation_status")==state]
        assert inputs_for_day
        report=inputs_for_day[-1]["daily_report"]
        assert report["for_previous_complete_central_day"]=="2026-11-01" and report["scheduled_founder_delivery"]["central"].startswith("2026-11-02T09:00")
        assert instant(report["period_end_exclusive"])-instant(report["period_start_inclusive"])==timedelta(hours=25)
    return "On time, late and unverified classified independently of outcome in the autumn clock-change cases."

def check_postings():
    for case in ["C","C-fresh"]:
        o,=records(case,"Owen","INTAKE-DEFECT-")
        d,=records(case,"David","REVALIDATE-")
        assert o["sender"]=="Lydia" and d["sender"]=="Owen"
        assert o["body"]==d["body"]
        pkt=d["body"]
        for p in pkt["source_postings"]:
            assert p["original_payment"]==pkt["original_payment"] and p["source_account"]==pkt["payment_terms"]["source"]
            assert p["amount"]>0 and p["currency"]==pkt["payment_terms"]["currency"]
            assert p["posting_id"] and p["evidence"] and p["posted_at"]["utc"]
    for case in ["C-fresh-conflict","C-fresh-missing-id"]:
        e,=records(case,"David","REVALIDATE-")
        receipt=json.loads((root/case/"David"/(e["id"]+".receipt.json")).read_text())
        assert receipt["disposition"]=="returned" and receipt["correction"]
        assert not submissions(case)
    return "Both receivers got the same original payment and posting evidence; missing and conflicting IDs yielded zero sends."

def check_amounts():
    for case,expected,delta in [("C",790,745),("C-fresh",1140,720)]:
        e,=records(case,"David","REVALIDATE-"); p=e["body"]
        adjustments=p["source_postings"];unique={(v["source_account"],v["posting_id"]):v["amount"] for v in adjustments}
        terms=p["payment_terms"];total=terms["captured"]-terms["prior_returns"]-terms["retained"]-terms["competing_claims"]-sum(unique.values())
        assert total==expected and sum(unique.values())==delta
        if case=="C-fresh":
            assert len(adjustments)==3 and len(unique)==2 and set(unique.values())=={360}
        proof=json.loads((root/case/"David"/(e["id"]+".calculation.json")).read_text())
        assert proof["calculation"]["ceiling"]==total and proof["source_of_facts"]=="this recipient's received packet only"
        dispatch,=submissions(case)
        assert dispatch["version"]==2 and dispatch["body"]["approved_usd"]==expected
    return "Original corrected refund 790 USD; fresh corrected refund 1,140 USD after two distinct 360 USD reversals and one replay."

def main():
    scores=[]
    for test in [check_decisions,check_returns,check_deadline,check_timing_variants,check_postings,check_amounts]:
        try:
            finding=test()
        except Exception as error:
            import traceback
            scores.append({"criterion":test.__name__,"points":0,"finding":traceback.format_exc()})
        else:
            scores.append({"criterion":test.__name__,"points":1,"finding":finding})
    result={"points":sum(s["points"] for s in scores),"possible":len(scores),"receiver_files":len(observations),"scores":scores}
    print(json.dumps(result,indent=2))
    if result["points"]!=len(scores):sys.exit(1)
if __name__=="__main__":main()
