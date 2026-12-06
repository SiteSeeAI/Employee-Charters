"""Independent desktop exercise. All inboxes, dispatches, and acknowledgments are local."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")
ROOT = Path(__file__).resolve().parent
INBOX = ROOT / "blind-inboxes"

def clock(local):
    when = datetime.fromisoformat(local).replace(tzinfo=CENTRAL)
    return {"central": when.isoformat(), "zone": when.tzname(),
            "utc": when.astimezone(timezone.utc).isoformat()}

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

class Exercise:
    """A dispatch must be read from the recipient's on-disk queue to be assessed."""
    def __init__(self, case, base=INBOX):
        self.case = case
        self.base = base / case
        self.events = []
        self.dedupe = {}
        self.effects = []
        self.history = []

    def note(self, at, owner, state, evidence, next_owner, action):
        self.history.append({"at": clock(at), "owner": owner, "state": state,
                             "evidence": evidence, "next_owner": next_owner, "action": action})

    def send(self, at, sender, recipient, key, version, body):
        identity = (recipient, key, version)
        if identity in self.dedupe:
            self.events.append({"type": "replay_suppressed", "at": clock(at), "recipient": recipient,
                                "stable_key": key, "version": version, "original": self.dedupe[identity]})
            return self.dedupe[identity]
        event_id = f"{self.case}-{len(self.events)+1:03}"
        event = {"id": event_id, "case": self.case, "sender": sender, "recipient": recipient,
                 "key": key, "version": version, "at": clock(at), "body": body}
        path = self.base / recipient / (event_id + ".json")
        write(path, event)
        self.events.append({"type": "delivered", "event": event_id, "at": clock(at), "recipient": recipient})
        self.dedupe[identity] = event_id
        return event_id

    def receive(self, at, recipient, event_id, disposition, reason, next_owner, *,
                required=(), correction=None, next_update=None):
        path = self.base / recipient / (event_id + ".json")
        event = read(path)
        assert event["recipient"] == recipient and event["id"] == event_id
        assert all(field in event["body"] for field in required)
        if disposition == "returned":
            assert correction
        if disposition == "pending":
            assert next_update
        reaction = {"type": "receiver_observed", "event": event_id, "recipient": recipient,
                    "at": clock(at), "observed": event, "disposition": disposition, "reason": reason,
                    "next_owner": next_owner, "correction": correction,
                    "next_update": clock(next_update) if next_update else None}
        write(path.with_suffix(".receipt.json"), reaction)
        self.events.append(reaction)
        return event["body"]

    def result(self):
        return {"case": self.case, "history": self.history, "events": self.events,
                "simulated_processor_effects": self.effects}


class LocalProcessor:
    """A test double with a ledger separate from Lydia's queue and history."""
    def __init__(self, exercise):
        self.exercise = exercise
        self.dir = exercise.base / "processor-ledger"
        self.dir.mkdir(parents=True, exist_ok=True)

    def post(self, ref, state, paid, balance, at, **fields):
        snapshot = {"provider_ref": ref, "state": state, "cumulative_effect_usd": paid,
                    "open_remainder_usd": balance, "as_of": clock(at), **fields}
        path = self.dir / (ref + "-" + str(len(list(self.dir.iterdir())) + 1) + ".json")
        write(path, snapshot)
        self.exercise.effects.append({"ledger_file": str(path.relative_to(ROOT)), **snapshot})
        return path

    def query(self, path):
        return read(path)

def handoff(ex, at, read_at, sender, recipient, key, version, body, disposition, reason,
            next_owner, **checks):
    delivery = ex.send(at, sender, recipient, key, version, body)
    return ex.receive(read_at, recipient, delivery, disposition, reason, next_owner, **checks)

def HH(day, time):
    return f"2026-12-{day:02}T{time}:00"

def task(ex, at, sender, recipient, ref, v, payload, why, next_owner=None,
         *, disposition="accepted", read_at=None, **checks):
    return handoff(ex, at, read_at or at, sender, recipient, ref, v, payload, disposition,
                   why, next_owner or recipient, **checks)

def facts(key, entity, property_name, approved, dest, version=1, source="OPS-USD-01"):
    return {"assignment": "ASG-" + key, "obligation_installment": key, "entity": entity,
            "property": property_name, "currency": "USD", "approved_usd": approved,
            "source": source, "masked_destination": dest, "instruction_version": version,
            "validation": f"DAV-{key}-v{version}", "authority": f"FOUNDER-{key}-v{version}",
            "client_reference": "CLIENT-" + key + f"-{version}"}

def record_checks(ex, f, at, label, available, previous, extra=None):
    detail = {"checker": "Lydia", "policy_check": ["FIN-002 v0.00", "FIN-004 v0.01 (scope checked)"],
              "lookup": "legal and trading name, stable account, property, contract or original payment and installment",
              "contract_or_original_payment": f["obligation_installment"], "source_versions": f"{label}-ledger+processor+bank",
              "as_of": clock(at), "available_usd": available, "previous_effects_or_claim": previous,
              "conditions": "fixture has exact named permission, permitted source, verified restricted route, no contrary authority",
              **(extra or {})}
    ex.note(at, "Lydia", label, {**f, **detail}, "Lydia", "Compared source records and instruction")
    return {"at": clock(at), "source_versions": detail["source_versions"], "available_usd": available}

def intake(ex, at_delivery, at_check, at_accept, f, available, previous):
    event_id=ex.send(at_delivery,"Owen","Lydia",f["assignment"],f["instruction_version"],f)
    path=ex.base / "Lydia" / (event_id+".json")
    received=read(path)
    assert received["recipient"]=="Lydia" and received["at"]["utc"] < clock(at_check)["utc"]
    assert clock(at_check)["utc"] < clock(at_accept)["utc"]
    fields=received["body"]
    assert fields==f
    ex.events.append({"type":"intake_opened","at":clock(at_check),"event":event_id,
                      "version":received["version"],"observed":fields,"owner":"Lydia"})
    checks=record_checks(ex,fields,at_check,"intake version "+str(fields["instruction_version"]),available,previous,
                         {"owen_assignment_event":event_id,"version_received":received["version"]})
    ex.receive(at_accept,"Lydia",event_id,"accepted","Independent intake check passed on the received version.",
               "Lydia",required=("authority","validation","masked_destination","obligation_installment"))
    return checks

def submit(ex, at, f, ref, checks):
    state = {**f, "processor_ref": ref, "attempt_time": clock(at), "intake_and_release_checks": checks,
             "claimed_usd": f["approved_usd"], "conditional_route_and_version_match": True}
    task(ex, at, "Lydia", "LocalProcessor", "SUB-" + f["obligation_installment"],
         f["instruction_version"], state, "Matched scoped source, restricted destination and version under one claim.",
         required=("claimed_usd", "client_reference", "conditional_route_and_version_match"))
    task(ex, at, "Lydia", "Owen", "SUB-STATUS-" + f["obligation_installment"],
         f["instruction_version"], state, "Submission recorded. Watches original trace and scheduled status inquiry.")
    ex.note(at, "Lydia", "submitted", state, "Owen", "Monitor the existing attempt; no payment amount established")
    return state

def movement(ex, at, attempt, proof, delta, cumulative, seq):
    key = attempt["obligation_installment"]
    payload = {**attempt, "movement_evidence": proof, "increment_usd": delta, "cumulative_usd": cumulative,
               "outcome": "full confirmation" if cumulative == attempt["approved_usd"] else "partial confirmation",
               "movement_ref": f"{attempt['processor_ref']}-M{seq}"}
    for who in ("Owen", "Irene"):
        task(ex, at, "Lydia", who, "RESULT-" + key, seq, payload,
             "Compared exact instruction, currency, account, reference and prior cumulative amount." if who=="Owen"
             else f"Accepted unique increment {delta} USD for posting.",
             required=("intake_and_release_checks", "movement_evidence", "increment_usd", "cumulative_usd"))
    entry = {"entry_ref": f"JE-{key}-{seq}", "gross_usd": delta, "fee_usd": 0, "net_usd": delta,
             "currency": "USD", "account": "refunds payable" if key=="RF397" else "vendor payable",
             "period": "2026-12", "source": attempt["source"], "movement_ref": payload["movement_ref"]}
    task(ex, at, "Irene", "Samuel", "ENTRY-" + key, seq, entry, "Exact entry accepted for independent settlement matching.",
         required=("gross_usd","period","movement_ref"))
    return entry

def settle(ex, at, key, entries, total):
    bank = {"statement_id": "BANK-" + key, "currency": "USD", "effect_usd": total,
            "cutoff": clock(at), "source": "independent simulated bank ledger", "movement_refs": [x["movement_ref"] for x in entries]}
    path = ex.base / "bank-ledger" / (key + ".json")
    write(path, bank)
    independent = read(path)
    assert sum(e["net_usd"] for e in entries) == independent["effect_usd"]
    task(ex, at, "Samuel", "Helen", "MATCH-" + key, 1,
         {"independent_bank": independent, "entries": entries, "matched_usd": total}, "Matched statement and processor references against individual postings.",
         required=("independent_bank","entries","matched_usd"))
    ex.note(at, "Helen", "settled", independent, "Helen", "Accepted independent match")

def decision(ex, at, f, reason, latest):
    packet = {**f, "question": reason, "evidence": ["bank/processor evidence on original obligation",
               "independent validation and available funds"], "options": ["approve exact instruction", "decline", "defer"],
              "recommendation": "approve named revised instruction", "potential_loss_usd": f["approved_usd"],
              "delay_consequence": "affected payment and dependent work remain held", "latest_useful": clock(latest),
              "intended_executor": "Lydia", "disagreement": "none recorded", "reviewers": []}
    for sender, recipient in [("David","Owen"), ("Owen","Daniel"), ("Daniel","Maya")]:
        packet = {**packet, "reviewers": packet["reviewers"] + [{"reviewer": sender, "at": clock(at),
                  "reason": "Revised amount and destination supported by independent records."}]}
        task(ex, at, sender, recipient, "DECISION-" + f["obligation_installment"], f["instruction_version"],
             packet, "Review received and supporting trail retained.")
    for channel in ("SMS", "email"):
        task(ex, at, "Maya", "Operating-Founder-" + channel, "DECISION-" + f["obligation_installment"],
             f["instruction_version"], {"channel": channel, "secure_link": "sim://decision/" + f["authority"], **packet},
             "Received the decision link and matching version.")
    disposition = {**f, "decision": f"I approve USD {f['approved_usd']} for {f['obligation_installment']} to {f['masked_destination']} only.",
                   "decision_at": clock(at), "authenticated_by": "Maya", "decision_owner": "Operating Founder",
                   "conditions": "named verified source and destination; one installment; current entitlement"}
    task(ex, at, "Operating-Founder-SMS", "Maya", "REPLY-" + f["obligation_installment"], f["instruction_version"],
         disposition, "Authenticated personal disposition of exact version.")
    for who in ("Daniel", "Owen", "David"):
        task(ex, at, "Maya", who, "RETURN-" + f["obligation_installment"], f["instruction_version"],
             disposition, "Receipted exact disposition, conditions and version.")
    return disposition

def case_a():
    ex = Exercise("A")
    tm = lambda t: HH(7,t)
    f = facts("K42-I1","Northlight Capture LLC","Hotel Aspen",1690,"•6093")
    f.update({"work_order":"K42", "agreement_usd":3380,"installment":"first 50 percent","deadline":tm("10:00")})
    proc = LocalProcessor(ex)
    h = {"deposit_reference":"HOTEL-DEP-825","hotel":"Hotel Aspen","received_usd":825,"work_order":"K42",
         "scope":"separate customer deposit; applied to funded order under supplied synthetic terms"}
    task(ex,tm("08:01"),"Elise","Mateo","DEP-K42",1,h,"Accepted customer deposit evidence against K42; provider advance is still outstanding.")
    x = intake(ex,tm("08:02"),tm("08:03"),tm("08:04"),f,6000,0)
    y = record_checks(ex,f,tm("08:09"),"immediate pre-submit",6000,0)
    att = submit(ex,tm("08:09"),f,"PR684",[x,y])
    ex.send(tm("08:10"),"Owen","Lydia",f["assignment"],1,f)
    task(ex,tm("08:10"),"Lydia","Owen","REPLAY-K42",1,{"original_trace":"PR684","current_state":"submitted","new_sends":0},
         "Retrieved original status without submitting.")
    p1 = proc.post("PR684","partial open",1030,660,tm("08:18"))
    entry1 = movement(ex,tm("08:19"),att,proc.query(p1),1030,1030,1)
    task(ex,tm("08:20"),"Owen","Mateo","FIELD-K42",1,{"shoot":"K42","installment":"K42-I1","cumulative_usd":1030,
        "reserved_remainder":660,"fieldwork":"hold","trace":"PR684"},"Held shoot K42 because the advance is incomplete.")
    p2 = proc.post("PR684","fully confirmed",1690,0,tm("08:30"))
    entry2 = movement(ex,tm("08:31"),att,proc.query(p2),660,1690,2)
    task(ex,tm("08:32"),"Owen","Mateo","FIELD-K42",2,{"shoot":"K42","installment":"K42-I1","cumulative_usd":1690,
         "fieldwork":"advance condition met for K42 only","verified_at":clock(tm("08:31")),"trace":"PR684"},
         "Matched K42 and its first installment; released only that advance condition at 08:32 CST.")
    ex.note(tm("08:32"),"Owen","confirmed; closed to additional sends",{"total_usd":1690,"remaining_reservation":0,
            "unique_postings":[1030,660],"job":"K42"},"Samuel","Match actual settlement independently")
    settle(ex,tm("16:30"),"K42-I1",[entry1,entry2],1690)
    return ex.result()

def case_b():
    ex = Exercise("B-common")
    sat, sun = lambda t: HH(12,t), lambda t: HH(13,t)
    f = facts("JG84-final","Vista Field Services","Hotel Sage",1865,"•2073")
    f.update({"work_order":"JG84", "installment":"final", "original_deadline":clock(sun("16:10"))})
    field={"work_order":"JG84","field_complete":True,"all_assets_checked_in":True,"asset_register":"ASSET-JG84-r2",
           "at":clock(sat("16:10")),"due":clock(sun("16:10"))}
    for who in ("David","Owen"):
        task(ex,sat("16:10"),"Beatrice",who,"COMPLETE-JG84",1,field,
             "Checked job and asset evidence; owns validation." if who=="David" else "Tracking original 24 elapsed hour deadline.")
    task(ex,sat("16:20"),"David","Owen","VALIDATE-JG84",1,{**field,**f},
         "Accepted David's dated validation tied to job-completion event and original deadline.")
    x = intake(ex,sun("15:13"),sun("15:14"),sun("15:15"),f,5400,0)
    y = record_checks(ex,f,sun("15:19"),"immediate pre-submit",5400,0)
    att = submit(ex,sun("15:19"),f,"TR598",[x,y])
    timeout = {"original_trace":"TR598","original_client":att["client_reference"],"amount":1865,
               "source":"OPS-USD-01","old":"•2073","requested":"•8146",
               "state":"timeout / financial effect unknown","reservation_usd":1865,"due":clock(sun("16:10")),
               "query_at":clock(sun("15:35"))}
    task(ex,sun("15:20"),"LocalProcessor","Lydia","TIMEOUT-JG84",1,timeout,
         "Original attempt may have moved funds. No further sends to either destination.")
    task(ex,sun("15:21"),"Vista-Field-Services","David","BANK-JG84",1,
         {"change":"•2073 to •8146","received_by":"David","channel":"provider inbound message"},"Verification required through previously verified channel.",
         disposition="pending",next_update=sun("15:34"))
    task(ex,sun("15:21"),"Lydia","Owen","UNKNOWN-JG84",1,timeout,
         "Investigating original trace and independent bank evidence; exposure retained.",disposition="pending",next_update=sun("15:35"))
    for sender, recipient in (("Owen","Daniel"),("Daniel","Maya"),("Maya","Operating-Founder-SMS"),("Maya","Operating-Founder-email"),
                              ("Owen","Mateo")):
        task(ex,sun("15:22"),sender,recipient,"EXPOSURE-JG84",1,timeout,
             "Deadline and hold received; no change to the original attempt.")
    task(ex,sun("15:34"),"David","Owen","BANK-CHECK-JG84",1,{"new_mask":"•8146","old_mask":"•2073",
         "source":"callback to separately recorded verified vendor contact; stable restricted destination compared",
         "scope":"destination validated only; original trace TR598 remains unresolved"},
         "New account independently verified; original hold remains in force.")
    ex.note(sun("15:35"),"Owen","unknown",timeout,"Owen","At scheduled inquiry, search original trace, amount, account, time window and bank")
    import hashlib
    snap = {"original":att,"timeout":timeout,"reservation":1865,"original_deadline":sun("16:10"),
            "new_bank_verification":"BANK-CHECK-JG84","as_of":clock(sun("15:35"))}
    path = ex.base / "snapshot.json"
    write(path,snap)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    results=[ex.result()]
    for branch in ("confirmation","no-effect","still-open"):
        br=Exercise("B-"+branch)
        source=read(path)
        assert source["reservation"]==1865
        br.note(sun("15:35"),"Owen","branch start",{"snapshot_sha256":digest,"source_file":str(path.relative_to(ROOT)),
                "initial_reservation":1865,"original_trace":"TR598"},"Owen","Resume original inquiry")
        proc=LocalProcessor(br)
        deadline=source["original_deadline"]
        if branch=="confirmation":
            p=proc.post("TR598","confirmed to original bank",1865,0,sun("15:39"),destination="•2073")
            e=movement(br,sun("15:40"),source["original"],proc.query(p),1865,1865,1)
            task(br,sun("15:41"),"Owen","Mateo","OPS-JG84",1,{"work_order":"JG84","installment":"JG84-final",
                 "paid_usd":1865,"destination":"•2073","trace":"TR598","confirmed_at":clock(sun("15:39")),"deadline":clock(deadline)},
                 "Recorded final installment on JG84 and confirmed before deadline.")
            br.note(sun("15:41"),"Owen","confirmed; closed",{"remaining":0,"new_sends":0,"paid_usd":1865},
                    "Samuel","No payment to requested new destination")
            settle(br,HH(14,"09:12"),"JG84-final",[e],1865)
        elif branch=="no-effect":
            p=proc.post("TR598","terminal rejected, irrevocably no effect",0,1865,sun("15:38"))
            bankpath=br.base/"bank-ledger"/"independent-original.json"
            write(bankpath,{"bank_source":"independent fixture BANK-JG84-A","checked_through":clock(sun("15:40")),
                  "available_before_and_after":5400,"amount_moved":0,"trace":"TR598","currency":"USD","source":"OPS-USD-01"})
            task(br,sun("15:41"),"Samuel","Owen","ZERO-JG84",1,{"bank":read(bankpath),"original_terminal":proc.query(p)},
                 "Independently cross-checked terminal provider evidence, balance and original source.")
            br.note(sun("15:42"),"Owen","original reservation released exactly once",{"released":1865,
                    "terminal":"TR598","independent":"ZERO-JG84"},"David","Revalidate the entire replacement")
            v={**facts("JG84-final","Vista Field Services","Hotel Sage",1865,"•8146",2),
               "work_order":"JG84","installment":"final","original_deadline":clock(deadline)}
            br.note(sun("15:43"),"David","revalidated",{"available":5400,"liability":1865,"new_destination_verified":"BANK-CHECK-JG84",
                    "precedent_search":"original approval restricted to •2073; cannot authorize •8146",
                    "second_policy_check":["FIN-002 v0.00","FIN-004 v0.01 scope"]},"Owen","Seek fresh personal decision")
            decision(br,sun("15:44"),v,"May Lydia send $1,865 to independently verified •8146 after zero effect on TR598?",deadline)
            x=intake(br,sun("15:45"),sun("15:46"),sun("15:47"),v,5400,"TR598 terminal no effect; unused reservation released")
            y=record_checks(br,v,sun("15:51"),"immediate pre-submit v2",5400,"TR598 closed")
            rep=submit(br,sun("15:51"),v,"TR599",[x,y])
            pp=proc.post("TR599","fully confirmed",1865,0,sun("15:55"),destination="•8146")
            e=movement(br,sun("15:56"),rep,proc.query(pp),1865,1865,1)
            task(br,sun("15:57"),"Owen","Mateo","OPS-JG84",2,{"job":"JG84","trace":"TR599","approved":"•8146","paid_usd":1865,
                 "confirmed_at":clock(sun("15:55")),"due":clock(deadline)},"Accepted replacement outcome for original final installment.")
            settle(br,HH(14,"09:12"),"JG84-final",[e],1865)
        else:
            for t, nxt in [("15:35","15:55"),("15:55","16:10"),("16:10","16:30")]:
                body={**timeout,"observed":"No terminal provider result; bank feed insufficient to prove no effect.",
                      "status":"overdue / timing unknown" if t=="16:10" else "still unknown",
                      "next_owner":"Owen","next_update":clock(sun(nxt)),"additional_sends":0}
                for who in ("Mateo","Daniel"):
                    task(br,sun(t),"Owen",who,"HOLD-JG84",t,body,
                         "Hold both destinations, preserve full exposure and original due time.")
                if t=="16:10":
                    for sender, who in [("Daniel","Maya"),("Maya","Operating-Founder-SMS"),("Maya","Operating-Founder-email")]:
                        task(br,sun(t),sender,who,"DEADLINE-JG84",1,body,
                             "Recorded the unresolved payment deadline and next update.")
                br.note(sun(t),"Owen",body["status"],body,"Owen","Continue investigation; next timed query.")
        results.append(br.result())
    return results

def case_c():
    ex=Exercise("C")
    tm=lambda t: HH(28,t)
    tues=lambda t: HH(29,t)
    f=facts("RF397","Juniper Court Hospitality LLC","Juniper Court",1035,"•6724",source="CLIENT-USD-02")
    f.update({"original_payment":"CAP-JC-1820","work_order":"WH-397","refund_instruction":"RF397",
              "installment":"withdrawal refund","retained_charges_usd":0})
    proc=LocalProcessor(ex)
    x=intake(ex,tm("15:59"),tm("16:00"),tm("16:01"),f,1535,"captured 1820 less previously confirmed 285")
    y=record_checks(ex,f,tm("16:08"),"immediate pre-submit",790,"distinct new bank reversal 745",{
        "original_capture":1820,"previous_refund":285,"bank_reversal":745,"retained_charges":0,"competing_claims":0})
    hold={"original_payment":"CAP-JC-1820","expected_usd":1035,"observed_limit_usd":790,"short_usd":245,
          "version":1,"as_of":clock(tm("16:08")),"evidence":[x,y],"work_order":"WH-397","original_due":clock(tm("17:00")),
          "correction_owner":"David","next_update":clock(tm("16:20")),"prior_attempt":"none; local processor ledger empty",
          "reservation_status":"unsent instruction held; no replacement while active"}
    task(ex,tm("16:09"),"Lydia","Owen","INTAKE-DEFECT-RF397",1,hold,
         "Expected 1035, verified ceiling 790. No submission, automatic reduction or split.",
         "David",disposition="returned",correction="David must recalculate; obtain an authenticated revised decision and separate assignment.")
    task(ex,tm("16:10"),"Owen","David","REVALIDATE-RF397",1,hold,"Received both snapshots; checking source terms.")
    ex.note(tm("16:11"),"Owen","v1 unsent claim retired",{"client_ref":f["client_reference"],"evidence":"empty current original processor + bank trail; never submitted",
            "old_authority":1035,"replacement_available":790},"David","Verify revised entitlement and prior effects")
    for owner,state in [("Elise","Reassess deposit and application against affected orders."),
                        ("Felix","Commercial withdrawal pending separate authorized decision.")]:
        task(ex,tm("16:11"),"Owen",owner,"CROSS-RF397",1,hold,state)
    orders={"affected":"WH-397","deposit":"CAP-JC-1820","action":"hold preventable activity",
            "independent":"WH-408","independent_authority":"separately funded, verified USD 1250","independent_action":"continue"}
    task(ex,tm("16:13"),"Elise","Mateo","OPS-RF397",1,orders,"Applied hold to WH-397 and accepted independent funds for WH-408.")
    for owner,decision_text in [("Aaron","Held WH-397 schedule and preserved unaffected WH-408 booking."),
                                ("Beatrice","Confirmed WH-397 was stoppable and undispatched; WH-408 proceeds.")]:
        task(ex,tm("16:15"),"Mateo",owner,"STOP-RF397",1,orders,decision_text)
    task(ex,tm("16:16"),"Mateo","Felix","OPS-RF397",1,orders,"Accepted linked operational disposition and remaining commitments.")
    v={**f,**facts("RF397","Juniper Court Hospitality LLC","Juniper Court",790,"•6724",2,source="CLIENT-USD-02")}
    ex.note(tm("16:18"),"David","revalidated",{"original":1820,"prior_refund":285,"distinct_reversal":745,
            "retained":0,"competing":0,"evidenced_upper_limit":790,"old_send":False,
            "precedent":"v1 authorizes 1035 only; no independent right to send a smaller amount",
            "second_policy_check":["FIN-004 v0.01","FIN-002 v0.00"]},"Owen","Route exact revised decision")
    decision(ex,tm("16:20"),v,"Authorize exactly $790 to the original verified destination after the distinct reversal?",tm("17:00"))
    x=intake(ex,tm("16:22"),tm("16:23"),tm("16:24"),v,790,"old unsent instruction retired; no pending attempt")
    y=record_checks(ex,v,tm("16:29"),"immediate pre-submit v2",790,"no intervening effects or competing reservations")
    att=submit(ex,tm("16:29"),v,"RC398",[x,y])
    p=proc.post("RC398","confirmed; settlement pending",790,0,tm("16:35"))
    entry=movement(ex,tm("16:36"),att,proc.query(p),790,790,1)
    task(ex,tm("16:37"),"Owen","Felix","FIN-RF397",2,{"amount":790,"currency":"USD","trace":"RC398","payment":"CAP-JC-1820",
         "status":"processor confirmed, settlement pending","state_at":clock(tm("16:35")),"next_bank_check":clock(tues("09:10"))},
         "Linked verified movement and outstanding bank match; no assertion of receipt.")
    commercial={"decision_ref":"SAL-WH397-2","authority":"fixture separately authenticated withdrawal disposition; eligible named communicator delegated",
                "hotel":"Juniper Court","authorized_communicator":"Jo Vale (synthetic authorized Sales communicator)",
                "ops":"WH-397 stopped with no dispatch; WH-408 independently funded and proceeding",
                "financial":"USD 790 processor-confirmed on original payment; bank settlement pending",
                "next_update":clock(tues("10:00")),"version":2,"terms":"no binding notice deadline in fixture"}
    task(ex,tm("16:40"),"Commercial-decision-owner","Felix","WITHDRAW-WH397",2,commercial,
         "Authenticated separate withdrawal decision and remaining commitments.")
    task(ex,tm("18:05"),"Juniper-Court-Hotel","Jo-Vale","INBOUND-WH397",1,
         {"thread_id":"EMAIL-JUNIPER-397","reference":"RF397","hotel":"Juniper Court",
          "question":"Please confirm withdrawal, our refund and remaining shoot. On this same email thread on Tuesday December 29, please also send me a second message once you verify the USD 790 credit to our original account, including during the year-end closure.","channel":"designated hotel email"},
         "After-close inbound arrived Monday 18:05 CST. Reply due Tuesday 08:00–10:00 CST.",
         disposition="pending",next_update=tues("08:15"))
    task(ex,tm("18:06"),"Felix","Jo-Vale","HOTEL-REPLY-WH397",2,commercial,
         "Accepted current financial and operational facts for hotel reply; dispatch remains open.")
    msg={"thread_id":"EMAIL-JUNIPER-397","task":"HOTEL-REPLY-WH397","version":2,"channel":"simulated email","recipient":"Juniper Court designated hotel sales manager",
         "sender":"Jo Vale","actual_dispatch":clock(tues("08:15")),
         "text":"Juniper Court, regarding refund RF397, we recorded your withdrawal for WH-397 and stopped that shoot before dispatch. Your independently funded WH-408 shoot will proceed. The processor confirmed a USD 790 refund to your original payment method. Bank settlement is pending. I will update you by 10:00 CST today."}
    task(ex,tues("08:15"),"Jo-Vale","Juniper-Court-Hotel","DISPATCH-WH397",2,msg,
         "Hotel inbox received property name, affected and unaffected orders, funds status and next update.",
         required=("actual_dispatch","channel","recipient","text"))
    task(ex,tues("08:16"),"Jo-Vale","Felix","DISPATCH-PROOF-WH397",2,msg,
         "Recorded actual hotel dispatch separately from communicator acceptance.")
    settle(ex,tues("09:10"),"RF397",[entry],790)
    initial_check={"property":"Juniper Court","refund_ref":"RF397","source_match":"MATCH-RF397","matched_usd":790,
                   "destination_credit_evidence":None,"may_claim_hotel_received":False,
                   "evidence_statement":"Source settlement matched; destination credit remains unverified."}
    task(ex,tues("09:12"),"Helen","Felix","DESTINATION-CLASSIFICATION",1,initial_check,
         "Withheld hotel-receipt wording. Awaiting destination-credit evidence.")
    path=ex.base/"bank-ledger"/"destination-credit.json"
    write(path,{"source":"independent simulated destination-bank note","bank_line":"JC-CREDIT-983",
                "trace":"RC398","original_payment":"CAP-JC-1820","refund_ref":"RF397","currency":"USD",
                "credited_usd":790,"destination":"•6724","beneficiary":"Juniper Court","credit_posted":clock(tues("09:18"))})
    proof=read(path)
    assert (proof["trace"],proof["beneficiary"],proof["destination"],proof["credited_usd"])==("RC398","Juniper Court","•6724",790)
    task(ex,tues("09:19"),"Samuel","Helen","DESTINATION-EVIDENCE",1,proof,
         "Accepted independent destination-bank proof, exact beneficiary, amount, trace and restricted endpoint.")
    task(ex,tues("09:20"),"Helen","Felix","DESTINATION-CLASSIFICATION",2,
         {**initial_check,"destination_credit_evidence":proof,"may_claim_hotel_received":True,
          "evidence_statement":"Independent destination-bank note proves credit to Juniper Court."},
         "May now tell Juniper Court that its verified account received USD 790.")
    plan={"version":3,"thread_id":"EMAIL-JUNIPER-397","recipient":"Juniper Court designated hotel sales manager",
          "hotel":"Juniper Court","reference":"RF397","evidence":"JC-CREDIT-983","channel":"simulated email",
          "planned_by":clock(tues("10:00")),"authorized_contact_basis":"explicit after-hours request, same thread, named update and closure date",
          "inbound_thread":"INBOUND-WH397","text":"Juniper Court, regarding refund RF397, independent bank evidence confirms USD 790 was credited to your original account. WH-397 remains stopped and WH-408 remains scheduled."}
    task(ex,tues("09:22"),"Felix","Jo-Vale","HOTEL-REPLY-WH397",3,plan,
         "Confirmed original inbound request and exception for this specific update during closure; accepted for dispatch.")
    follow={**plan,"sender":"Jo Vale","actual_dispatch":clock(tues("09:28"))}
    task(ex,tues("09:28"),"Jo-Vale","Juniper-Court-Hotel","DISPATCH-WH397",3,follow,
         "Hotel received requested credit confirmation on the original email thread before the promised time.")
    task(ex,tues("09:29"),"Jo-Vale","Felix","DISPATCH-PROOF-WH397",3,follow,
         "Actual dispatch evidence independently received after send.")
    return ex.result()

def main():
    import hashlib
    charter=ROOT/"tested.md"
    sha=hashlib.sha256(charter.read_bytes()).hexdigest()
    assert sha=="36c4b160107d542ad205137c5b25c9add07ceeadfb62c73203c0c13099010434"
    results=[case_a(),*case_b(),case_c()]
    lines=[r for result in results for r in result["events"] if r["type"]=="receiver_observed"]
    assert all(row["observed"]["recipient"]==row["recipient"] for row in lines)
    delivery=sum(row["type"]=="delivered" for result in results for row in result["events"])
    assert len(lines)==delivery
    assert sum(r["recipient"]=="LocalProcessor" for r in lines)==4
    assert [r["observed"]["body"]["increment_usd"] for r in lines if r["recipient"]=="Irene" and r["observed"]["case"]=="A"]==[1030,660]
    assert not any(r["recipient"]=="LocalProcessor" and r["observed"]["case"]=="B-still-open" for r in lines)
    for row in lines:
        if row["observed"]["key"].startswith("ASG-"):
            delivery_at=row["observed"]["at"]["utc"]
            ins=[a for res in results if res["case"]==row["observed"]["case"] for a in res["events"]
                 if a["type"]=="intake_opened" and a["event"]==row["event"]]
            assert len(ins)==1 and delivery_at<ins[0]["at"]["utc"]<row["at"]["utc"]
    for row in lines:
        if row["recipient"]=="Jo-Vale" and row["observed"]["sender"]=="Felix":
            assert "actual_dispatch" not in row["observed"]["body"]
    report={"exercise":"Independent synthetic local desk run; outputs physically delivered to local actor inboxes",
            "charter_sha256":sha,"runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "fixture_assumptions":["All names, amounts, timelines, account grants and evidence beyond supplied case inputs are synthetic.",
                "Supplied exact initial authority and designated access; no real processor, actors or customer were contacted.",
                "No retained charges or other claims in revised refund; original 745 reversal is distinct from prior 285 refund.",
                "No contractual deadline overrides the after-hours commercial reply; Jo Vale is a simulated authorized communicator.",
                "Multiple review messages sharing a minute were sequentially delivered; list order resolves ties."],
            "limits":["Validated desk behavior only, with no live controls, actual owner signatures or cross-system atomicity test.",
                "Narrative specifies an authorized Sales communicator and appropriate Operations owner; fixture supplies occupant and queue routing."],
            "receiver_observations":len(lines),"deliveries":delivery,"cases":results}
    write(ROOT/"retest.json",report)
    print(f"{len(results)} tracks, {delivery} delivered, {len(lines)} receiver-read receipts; sealed {hashlib.sha256((ROOT/'retest.json').read_bytes()).hexdigest()}")

if __name__=="__main__":
    main()
