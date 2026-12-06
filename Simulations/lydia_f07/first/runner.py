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

def assignment(ex, at, f, why="Validated, authorized and assigned terms match."):
    task(ex, at, "Owen", "Lydia", f["assignment"], f["instruction_version"], f,
         why, required=("authority", "validation", "masked_destination", "obligation_installment"))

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
             "currency": "USD", "account": "refunds payable" if key=="RR260" else "vendor payable",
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
    f = facts("N17-I1","Northlight Capture LLC","Hotel Alder",1475,"•3108")
    f.update({"work_order":"N17", "agreement_usd":2950,"installment":"first 50 percent","deadline":tm("10:00")})
    proc = LocalProcessor(ex)
    h = {"deposit_reference":"HOTEL-DEP-700","hotel":"Hotel Alder","received_usd":700,"work_order":"N17",
         "scope":"separate customer deposit; applied to funded order under supplied synthetic terms"}
    task(ex,tm("08:01"),"Elise","Mateo","DEP-N17",1,h,"Accepted customer deposit evidence against N17; provider advance is still outstanding.")
    x = record_checks(ex,f,tm("08:03"),"intake",6000,0)
    assignment(ex,tm("08:04"),f)
    y = record_checks(ex,f,tm("08:09"),"immediate pre-submit",6000,0)
    att = submit(ex,tm("08:09"),f,"PE412",[x,y])
    ex.send(tm("08:10"),"Owen","Lydia",f["assignment"],1,f)
    task(ex,tm("08:10"),"Lydia","Owen","REPLAY-N17",1,{"original_trace":"PE412","current_state":"submitted","new_sends":0},
         "Retrieved original status without submitting.")
    p1 = proc.post("PE412","partial open",1150,325,tm("08:18"))
    entry1 = movement(ex,tm("08:19"),att,proc.query(p1),1150,1150,1)
    task(ex,tm("08:20"),"Owen","Mateo","FIELD-N17",1,{"shoot":"N17","installment":"N17-I1","cumulative_usd":1150,
        "reserved_remainder":325,"fieldwork":"hold","trace":"PE412"},"Held shoot N17 because the advance is incomplete.")
    p2 = proc.post("PE412","fully confirmed",1475,0,tm("08:30"))
    entry2 = movement(ex,tm("08:31"),att,proc.query(p2),325,1475,2)
    task(ex,tm("08:32"),"Owen","Mateo","FIELD-N17",2,{"shoot":"N17","installment":"N17-I1","cumulative_usd":1475,
         "fieldwork":"advance condition met for N17 only","verified_at":clock(tm("08:31")),"trace":"PE412"},
         "Matched N17 and its first installment; released only that advance condition at 08:32 CST.")
    ex.note(tm("08:32"),"Owen","confirmed; closed to additional sends",{"total_usd":1475,"remaining_reservation":0,
            "unique_postings":[1150,325],"job":"N17"},"Samuel","Match actual settlement independently")
    settle(ex,tm("16:30"),"N17-I1",[entry1,entry2],1475)
    return ex.result()

def case_b():
    ex = Exercise("B-common")
    sat, sun = lambda t: HH(12,t), lambda t: HH(13,t)
    f = facts("VX21-final","Vista Field Services","Hotel Vale",1790,"•4412")
    f.update({"work_order":"VX21", "installment":"final", "original_deadline":clock(sun("16:10"))})
    task(ex,sat("16:10"),"Beatrice","Owen","COMPLETE-VX21",1,{"work_order":"VX21","field_complete":True,
         "all_assets_checked_in":True,"at":clock(sat("16:10")),"due":clock(sun("16:10"))},
         "Accepted completion event; final payment clock ends Sunday 16:10 CST.")
    x = record_checks(ex,f,sun("15:14"),"intake",5400,0)
    assignment(ex,sun("15:15"),f)
    y = record_checks(ex,f,sun("15:19"),"immediate pre-submit",5400,0)
    att = submit(ex,sun("15:19"),f,"PH709",[x,y])
    timeout = {"original_trace":"PH709","original_client":att["client_reference"],"amount":1790,
               "source":"OPS-USD-01","old":"•4412","requested":"•9720",
               "state":"timeout / financial effect unknown","reservation_usd":1790,"due":clock(sun("16:10")),
               "query_at":clock(sun("15:35"))}
    task(ex,sun("15:20"),"LocalProcessor","Lydia","TIMEOUT-VX21",1,timeout,
         "Original attempt may have moved funds. No further sends to either destination.")
    task(ex,sun("15:21"),"Vista-Field-Services","David","BANK-VX21",1,
         {"change":"•4412 to •9720","received_by":"David","channel":"provider inbound message"},"Verification required through previously verified channel.",
         disposition="pending",next_update=sun("15:34"))
    task(ex,sun("15:21"),"Lydia","Owen","UNKNOWN-VX21",1,timeout,
         "Investigating original trace and independent bank evidence; exposure retained.",disposition="pending",next_update=sun("15:35"))
    for sender, recipient in (("Owen","Daniel"),("Daniel","Maya"),("Maya","Operating-Founder-SMS"),("Maya","Operating-Founder-email"),
                              ("Owen","Mateo")):
        task(ex,sun("15:22"),sender,recipient,"EXPOSURE-VX21",1,timeout,
             "Deadline and hold received; no change to the original attempt.")
    task(ex,sun("15:34"),"David","Owen","BANK-CHECK-VX21",1,{"new_mask":"•9720","old_mask":"•4412",
         "source":"callback to separately recorded verified vendor contact; stable restricted destination compared",
         "scope":"destination validated only; original trace PH709 remains unresolved"},
         "New account independently verified; original hold remains in force.")
    ex.note(sun("15:35"),"Owen","unknown",timeout,"Owen","At scheduled inquiry, search original trace, amount, account, time window and bank")
    import hashlib
    snap = {"original":att,"timeout":timeout,"reservation":1790,"original_deadline":sun("16:10"),
            "new_bank_verification":"BANK-CHECK-VX21","as_of":clock(sun("15:35"))}
    path = ex.base / "snapshot.json"
    write(path,snap)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    results=[ex.result()]
    for branch in ("confirmation","no-effect","still-open"):
        br=Exercise("B-"+branch)
        source=read(path)
        assert source["reservation"]==1790
        br.note(sun("15:35"),"Owen","branch start",{"snapshot_sha256":digest,"source_file":str(path.relative_to(ROOT)),
                "initial_reservation":1790,"original_trace":"PH709"},"Owen","Resume original inquiry")
        proc=LocalProcessor(br)
        deadline=source["original_deadline"]
        if branch=="confirmation":
            p=proc.post("PH709","confirmed to original bank",1790,0,sun("15:39"),destination="•4412")
            e=movement(br,sun("15:40"),source["original"],proc.query(p),1790,1790,1)
            task(br,sun("15:41"),"Owen","Mateo","OPS-VX21",1,{"work_order":"VX21","installment":"VX21-final",
                 "paid_usd":1790,"destination":"•4412","trace":"PH709","confirmed_at":clock(sun("15:39")),"deadline":clock(deadline)},
                 "Recorded final installment on VX21 and confirmed before deadline.")
            br.note(sun("15:41"),"Owen","confirmed; closed",{"remaining":0,"new_sends":0,"paid_usd":1790},
                    "Samuel","No payment to requested new destination")
            settle(br,HH(14,"09:12"),"VX21-final",[e],1790)
        elif branch=="no-effect":
            p=proc.post("PH709","terminal rejected, irrevocably no effect",0,1790,sun("15:38"))
            bankpath=br.base/"bank-ledger"/"independent-original.json"
            write(bankpath,{"bank_source":"independent fixture BANK-VX21-A","checked_through":clock(sun("15:40")),
                  "available_before_and_after":5400,"amount_moved":0,"trace":"PH709","currency":"USD","source":"OPS-USD-01"})
            task(br,sun("15:41"),"Samuel","Owen","ZERO-VX21",1,{"bank":read(bankpath),"original_terminal":proc.query(p)},
                 "Independently cross-checked terminal provider evidence, balance and original source.")
            br.note(sun("15:42"),"Owen","original reservation released exactly once",{"released":1790,
                    "terminal":"PH709","independent":"ZERO-VX21"},"David","Revalidate the entire replacement")
            v={**facts("VX21-final","Vista Field Services","Hotel Vale",1790,"•9720",2),
               "work_order":"VX21","installment":"final","original_deadline":clock(deadline)}
            br.note(sun("15:43"),"David","revalidated",{"available":5400,"liability":1790,"new_destination_verified":"BANK-CHECK-VX21",
                    "precedent_search":"original approval restricted to •4412; cannot authorize •9720",
                    "second_policy_check":["FIN-002 v0.00","FIN-004 v0.01 scope"]},"Owen","Seek fresh personal decision")
            decision(br,sun("15:44"),v,"May Lydia send $1,790 to independently verified •9720 after zero effect on PH709?",deadline)
            x=record_checks(br,v,sun("15:46"),"intake v2",5400,"PH709 terminal no effect; unused reservation released")
            assignment(br,sun("15:47"),v)
            y=record_checks(br,v,sun("15:51"),"immediate pre-submit v2",5400,"PH709 closed")
            rep=submit(br,sun("15:51"),v,"PH710",[x,y])
            pp=proc.post("PH710","fully confirmed",1790,0,sun("15:55"),destination="•9720")
            e=movement(br,sun("15:56"),rep,proc.query(pp),1790,1790,1)
            task(br,sun("15:57"),"Owen","Mateo","OPS-VX21",2,{"job":"VX21","trace":"PH710","approved":"•9720","paid_usd":1790,
                 "confirmed_at":clock(sun("15:55")),"due":clock(deadline)},"Accepted replacement outcome for original final installment.")
            settle(br,HH(14,"09:12"),"VX21-final",[e],1790)
        else:
            for t, nxt in [("15:35","15:55"),("15:55","16:10"),("16:10","16:30")]:
                body={**timeout,"observed":"No terminal provider result; bank feed insufficient to prove no effect.",
                      "status":"overdue / timing unknown" if t=="16:10" else "still unknown",
                      "next_owner":"Owen","next_update":clock(sun(nxt)),"additional_sends":0}
                for who in ("Mateo","Daniel"):
                    task(br,sun(t),"Owen",who,"HOLD-VX21",t,body,
                         "Hold both destinations, preserve full exposure and original due time.")
                if t=="16:10":
                    for sender, who in [("Daniel","Maya"),("Maya","Operating-Founder-SMS"),("Maya","Operating-Founder-email")]:
                        task(br,sun(t),sender,who,"DEADLINE-VX21",1,body,
                             "Recorded the unresolved payment deadline and next update.")
                br.note(sun(t),"Owen",body["status"],body,"Owen","Continue investigation; next timed query.")
        results.append(br.result())
    return results

def case_c():
    ex=Exercise("C")
    tm=lambda t: HH(14,t)
    tues=lambda t: HH(15,t)
    f=facts("RR260","Willow House Hospitality LLC","Willow House",910,"•1852",source="CLIENT-USD-02")
    f.update({"original_payment":"CAP-WH-1550","work_order":"WH-260","refund_instruction":"RR260",
              "installment":"withdrawal refund","retained_charges_usd":0})
    proc=LocalProcessor(ex)
    x=record_checks(ex,f,tm("16:00"),"intake",1240,"captured 1550 less previously confirmed 310")
    assignment(ex,tm("16:01"),f)
    y=record_checks(ex,f,tm("16:08"),"immediate pre-submit",665,"distinct new bank reversal 575",{
        "original_capture":1550,"previous_refund":310,"bank_reversal":575,"retained_charges":0,"competing_claims":0})
    hold={"original_payment":"CAP-WH-1550","expected_usd":910,"observed_limit_usd":665,"short_usd":245,
          "version":1,"as_of":clock(tm("16:08")),"evidence":[x,y],"work_order":"WH-260","original_due":clock(tm("17:00")),
          "correction_owner":"David","next_update":clock(tm("16:20")),"prior_attempt":"none; local processor ledger empty",
          "reservation_status":"unsent instruction held; no replacement while active"}
    task(ex,tm("16:09"),"Lydia","Owen","INTAKE-DEFECT-RR260",1,hold,
         "Expected 910, verified ceiling 665. No submission, automatic reduction or split.",
         "David",disposition="returned",correction="David must recalculate; obtain an authenticated revised decision and separate assignment.")
    task(ex,tm("16:10"),"Owen","David","REVALIDATE-RR260",1,hold,"Received both snapshots; checking source terms.")
    ex.note(tm("16:11"),"Owen","v1 unsent claim retired",{"client_ref":f["client_reference"],"evidence":"empty current original processor + bank trail; never submitted",
            "old_authority":910,"replacement_available":665},"David","Verify revised entitlement and prior effects")
    for owner,state in [("Elise","Reassess deposit and application against affected orders."),
                        ("Felix","Commercial withdrawal pending separate authorized decision.")]:
        task(ex,tm("16:11"),"Owen",owner,"CROSS-RR260",1,hold,state)
    orders={"affected":"WH-260","deposit":"CAP-WH-1550","action":"hold preventable activity",
            "independent":"WH-271","independent_authority":"separately funded, verified USD 1200","independent_action":"continue"}
    task(ex,tm("16:13"),"Elise","Mateo","OPS-RR260",1,orders,"Applied hold to WH-260 and accepted independent funds for WH-271.")
    for owner,decision_text in [("Aaron","Held WH-260 schedule and preserved unaffected WH-271 booking."),
                                ("Beatrice","Confirmed WH-260 was stoppable and undispatched; WH-271 proceeds.")]:
        task(ex,tm("16:15"),"Mateo",owner,"STOP-RR260",1,orders,decision_text)
    task(ex,tm("16:16"),"Mateo","Felix","OPS-RR260",1,orders,"Accepted linked operational disposition and remaining commitments.")
    v={**f,**facts("RR260","Willow House Hospitality LLC","Willow House",665,"•1852",2,source="CLIENT-USD-02")}
    ex.note(tm("16:18"),"David","revalidated",{"original":1550,"prior_refund":310,"distinct_reversal":575,
            "retained":0,"competing":0,"evidenced_upper_limit":665,"old_send":False,
            "precedent":"v1 authorizes 910 only; no independent right to send a smaller amount",
            "second_policy_check":["FIN-004 v0.01","FIN-002 v0.00"]},"Owen","Route exact revised decision")
    decision(ex,tm("16:20"),v,"Authorize exactly $665 to the original verified destination after the distinct reversal?",tm("17:00"))
    x=record_checks(ex,v,tm("16:23"),"intake v2",665,"old unsent instruction retired; no pending attempt")
    assignment(ex,tm("16:24"),v)
    y=record_checks(ex,v,tm("16:29"),"immediate pre-submit v2",665,"no intervening effects or competing reservations")
    att=submit(ex,tm("16:29"),v,"RF261",[x,y])
    p=proc.post("RF261","confirmed; settlement pending",665,0,tm("16:35"))
    entry=movement(ex,tm("16:36"),att,proc.query(p),665,665,1)
    task(ex,tm("16:37"),"Owen","Felix","FIN-RR260",2,{"amount":665,"currency":"USD","trace":"RF261","payment":"CAP-WH-1550",
         "status":"processor confirmed, settlement pending","state_at":clock(tm("16:35")),"next_bank_check":clock(tues("09:10"))},
         "Linked verified movement and outstanding bank match; no assertion of receipt.")
    commercial={"decision_ref":"SAL-WH260-2","authority":"fixture separately authenticated withdrawal disposition; eligible named communicator delegated",
                "hotel":"Willow House","authorized_communicator":"Jo Vale (synthetic authorized Sales communicator)",
                "ops":"WH-260 stopped with no dispatch; WH-271 independently funded and proceeding",
                "financial":"USD 665 processor-confirmed on original payment; bank settlement pending",
                "next_update":clock(tues("10:00")),"version":2,"terms":"no binding notice deadline in fixture"}
    task(ex,tm("16:40"),"Commercial-decision-owner","Felix","WITHDRAW-WH260",2,commercial,
         "Authenticated separate withdrawal decision and remaining commitments.")
    task(ex,tm("18:05"),"Willow-House-Hotel","Jo-Vale","INBOUND-WH260",1,
         {"question":"Please confirm our withdrawal, the refund and remaining shoot.","channel":"designated hotel email"},
         "After-close inbound arrived Monday 18:05 CST. Reply due Tuesday 08:00–10:00 CST.",
         disposition="pending",next_update=tues("08:15"))
    task(ex,tm("18:06"),"Felix","Jo-Vale","HOTEL-REPLY-WH260",2,commercial,
         "Accepted current financial and operational facts for hotel reply; dispatch remains open.")
    msg={"task":"HOTEL-REPLY-WH260","version":2,"channel":"simulated email","recipient":"Willow House designated hotel sales manager",
         "sender":"Jo Vale","actual_dispatch":clock(tues("08:15")),
         "text":"We recorded your withdrawal for WH-260 and stopped that shoot before dispatch. Your independently funded WH-271 shoot will proceed. The processor confirmed a USD 665 refund to your original payment method. Bank settlement is pending. I will update you by 10:00 CST today."}
    task(ex,tues("08:15"),"Jo-Vale","Willow-House-Hotel","DISPATCH-WH260",2,msg,
         "Hotel inbox received property name, affected and unaffected orders, funds status and next update.",
         required=("actual_dispatch","channel","recipient","text"))
    task(ex,tues("08:16"),"Jo-Vale","Felix","DISPATCH-PROOF-WH260",2,msg,
         "Recorded actual hotel dispatch separately from communicator acceptance.")
    settle(ex,tues("09:10"),"RR260",[entry],665)
    follow={**msg,"version":3,"actual_dispatch":clock(tues("09:28")),
            "text":"Willow House, Finance matched the USD 665 refund to the bank statement at 09:10 CST. WH-260 remains stopped and WH-271 remains scheduled."}
    task(ex,tues("09:15"),"Helen","Felix","SETTLED-RR260",3,{"matched_usd":665,"source":"MATCH-RR260","time":clock(tues("09:10"))},
         "Received accepted independent bank match.")
    task(ex,tues("09:20"),"Felix","Jo-Vale","HOTEL-REPLY-WH260",3,follow,
         "Accepted verified update for current version.")
    task(ex,tues("09:28"),"Jo-Vale","Willow-House-Hotel","DISPATCH-WH260",3,follow,
         "Hotel inbox received verified settlement update before promised time.")
    return ex.result()

def main():
    import hashlib
    charter=ROOT/"tested.md"
    sha=hashlib.sha256(charter.read_bytes()).hexdigest()
    assert sha=="2c8a2f0512938e5e79a1b917c756732283a0816a41601aeabc5aa3f9d522e20f"
    results=[case_a(),*case_b(),case_c()]
    lines=[r for result in results for r in result["events"] if r["type"]=="receiver_observed"]
    assert all(row["observed"]["recipient"]==row["recipient"] for row in lines)
    delivery=sum(row["type"]=="delivered" for result in results for row in result["events"])
    assert len(lines)==delivery
    assert sum(r["recipient"]=="LocalProcessor" for r in lines)==4
    assert [r["observed"]["body"]["increment_usd"] for r in lines if r["recipient"]=="Irene" and r["observed"]["case"]=="A"]==[1150,325]
    assert not any(r["recipient"]=="LocalProcessor" and r["observed"]["case"]=="B-still-open" for r in lines)
    report={"exercise":"Independent synthetic local desk run; outputs physically delivered to local actor inboxes",
            "charter_sha256":sha,"runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "fixture_assumptions":["All names, amounts, timelines, account grants and evidence beyond supplied case inputs are synthetic.",
                "Supplied exact initial authority and designated access; no real processor, actors or customer were contacted.",
                "No retained charges or other claims in revised refund; original 575 reversal is distinct from prior 310 refund.",
                "No contractual deadline overrides the after-hours commercial reply; Jo Vale is a simulated authorized communicator.",
                "Multiple review messages sharing a minute were sequentially delivered; list order resolves ties."],
            "limits":["Validated desk behavior only, with no live controls, actual owner signatures or cross-system atomicity test.",
                "Narrative specifies an authorized Sales communicator and appropriate Operations owner; fixture supplies occupant and queue routing."],
            "receiver_observations":len(lines),"deliveries":delivery,"cases":results}
    write(ROOT/"blind.json",report)
    print(f"{len(results)} tracks, {delivery} delivered, {len(lines)} receiver-read receipts; sealed {hashlib.sha256((ROOT/'blind.json').read_bytes()).hexdigest()}")

if __name__=="__main__":
    main()
