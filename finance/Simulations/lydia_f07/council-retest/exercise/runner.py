"""Independent desktop exercise. All inboxes, dispatches, and acknowledgments are local."""
from __future__ import annotations

import json
import argparse
import hashlib
import hmac
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "run"
INBOX = OUTPUT / "inboxes"

def clock(local):
    when = datetime.fromisoformat(local)
    when = when.replace(tzinfo=CENTRAL) if when.tzinfo is None else when.astimezone(CENTRAL)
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
    def __init__(self, case, base=None):
        self.case = case
        self.base = (base or INBOX) / case
        self.disposition = None
        self.unknown = set()
        self.submitted = set()
        self.initial_authority = {}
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
        self.exercise.effects.append({"ledger_file": str(path.relative_to(OUTPUT)), **snapshot})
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
    enforce_release(ex, f, assignment=False)
    assignment = deepcopy(f)
    if f["instruction_version"] > 1:
        assignment["decision_return_receipts"] = ex.disposition
        assignment["founder_disposition"] = accepted_return(ex, f)
    event_id=ex.send(at_delivery,"Owen","Lydia",f["assignment"],f["instruction_version"],assignment)
    path=ex.base / "Lydia" / (event_id+".json")
    received=read(path)
    assert received["recipient"]=="Lydia" and received["at"]["utc"] < clock(at_check)["utc"]
    assert clock(at_check)["utc"] < clock(at_accept)["utc"]
    fields=received["body"]
    assert fields==assignment
    ex.events.append({"type":"intake_opened","at":clock(at_check),"event":event_id,
                      "version":received["version"],"observed":fields,"owner":"Lydia"})
    checks=record_checks(ex,fields,at_check,"intake version "+str(fields["instruction_version"]),available,previous,
                         {"owen_assignment_event":event_id,"version_received":received["version"]})
    ex.receive(at_accept,"Lydia",event_id,"accepted","Independent intake check passed on the received version.",
               "Lydia",required=("authority","validation","masked_destination","obligation_installment"))
    return checks

def submit(ex, at, f, ref, checks):
    enforce_release(ex, f, assignment=True)
    assert all(check["available_usd"] >= f["approved_usd"] for check in checks) and len(checks) == 2
    ex.submitted.add((f["obligation_installment"], f["instruction_version"]))
    state = {**f, "processor_ref": ref, "attempt_time": clock(at), "intake_and_release_checks": checks,
             "claimed_usd": f["approved_usd"], "conditional_route_and_version_match": True}
    task(ex, at, "Lydia", f.get("transport_queue","LocalProcessor"), "SUB-" + f["obligation_installment"],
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
             "currency": "USD", "account": "refunds payable" if "original_payment" in attempt else "vendor payable",
             "period": at[:7], "source": attempt["source"], "movement_ref": payload["movement_ref"]}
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


def plus(at, seconds):
    utc = datetime.fromisoformat(clock(at)["utc"])
    return (utc + timedelta(seconds=seconds)).astimezone(CENTRAL).isoformat()

def observe(ex, who, event):
    return read(ex.base / who / (event + ".json"))

def receipt(ex, who, event):
    return read(ex.base / who / (event + ".receipt.json"))

def deliver(ex, at, sender, who, key, version, payload, note):
    event = ex.send(at, sender, who, key, version, payload)
    ex.receive(at, who, event, "accepted", note, who)
    return event

ROUTE = ("Operating-Founder", "Maya", "Daniel", "Owen", "David")
SCOPED = ("authority", "assignment", "obligation_installment", "entity", "property", "currency",
          "approved_usd", "source", "masked_destination", "instruction_version", "validation",
          "client_reference", "work_order", "installment")
AUTH_FIELDS = (*SCOPED, "original_payment", "original_deadline")
# This is an intentionally public fixture key. It authenticates only the local Founder test double.
FIXTURE_KEY = b"synthetic-offline-founder-only"
def signature(payload):
    return hmac.new(FIXTURE_KEY, json.dumps(payload, sort_keys=True).encode(), hashlib.sha256).hexdigest()

def accepted_return(ex, f):
    links = ex.disposition or []
    if len(links) != 4:
        raise ValueError("Founder disposition or required return receipt is missing")
    prior = None
    signed = None
    for (sender, who), event in zip(zip(ROUTE, ROUTE[1:]), links):
        try:
            envelope = observe(ex, who, event)
            seen = receipt(ex, who, event)
        except FileNotFoundError as error:
            raise ValueError("wrong-chain or missing return receipt") from error
        body = envelope["body"]
        if (envelope["sender"] != sender or envelope["recipient"] != who or
            envelope["version"] != f["instruction_version"] or seen["disposition"] != "accepted" or
            seen["observed"] != envelope or body["previous_receipt"] != prior):
            raise ValueError("return chain, accepted version or prior receipt mismatch")
        current = body["founder_record"]
        if not hmac.compare_digest(current["signature"], signature(current["content"])):
            raise ValueError("unauthenticated simulated Founder disposition")
        if signed is not None and current != signed:
            raise ValueError("Founder disposition changed in transit")
        signed, prior = current, event
    content = signed["content"]
    if (content["outcome"] != "approved" or content["decision_owner"] != "Operating Founder" or
            content["executor"] != "Lydia" or any(content.get(k) != f.get(k) for k in AUTH_FIELDS)):
        raise ValueError("no matching personal approval for exact instruction")
    return signed

def enforce_release(ex, f, assignment):
    key = f["obligation_installment"]
    if key in ex.unknown:
        raise ValueError("original effect unknown; both destinations blocked")
    if (key, f["instruction_version"]) in ex.submitted:
        raise ValueError("instruction already submitted")
    if f["instruction_version"] <= 1:
        original=ex.initial_authority.get(key)
        if original is None or any(f.get(k)!=original.get(k) for k in AUTH_FIELDS):
            raise ValueError("initial fixture authority absent or scope mismatch")
        return
    signed = accepted_return(ex, f)
    if assignment:
        ref = ex.dedupe.get(("Lydia", f["assignment"], f["instruction_version"]))
        if not ref:
            raise ValueError("Owen's separate assignment missing")
        try:
            item = receipt(ex, "Lydia", ref)
        except FileNotFoundError as error:
            raise ValueError("Lydia has not accepted Owen's assignment") from error
        event = item["observed"]
        if (item["disposition"] != "accepted" or event["sender"] != "Owen" or
            event["body"]["founder_disposition"] != signed or
            event["body"]["decision_return_receipts"] != ex.disposition or
            any(event["body"].get(k) != f.get(k) for k in AUTH_FIELDS)):
            raise ValueError("assignment sender, exact terms or version mismatch")

NAMES = {"David":"David Okafor", "Owen":"Owen T. Fischer", "Daniel":"Daniel Park", "Maya":"Maya Bennett"}

def notify_founder(ex, at, key, v, body):
    link = body.get("decision_link",f"sim://cases/{ex.case}/{key}/v{v}")
    sent = []
    for offset, channel in enumerate(("SMS", "email")):
        start = plus(at, offset)
        who = "Operating-Founder-" + channel
        notice = {**body, "channel": channel, "secure_link": link, "exact_version": v,
                  "intended_recipient": "Operating Founder verified fixture " + channel,
                  "initiated": clock(start), "actual_dispatch": clock(start),
                  "provider_reference": f"LOCAL-{ex.case}-{key}-{v}-{channel}", "error": None,
                  "dispatch_result": "local inbox accepted"}
        sent.append((who, ex.send(start, "Maya", who, key, v, notice)))
    # Email has already started while the SMS delivery receipt was outstanding.
    for who, event in sent:
        ex.receive(plus(at, 2), who, event, "accepted", "Opened current link from this channel.", who)
    return observe(ex, sent[1][0], sent[1][1])["body"]

def decision(ex, at, f, reason, latest, advisers, evidence):
    v, key = f["instruction_version"], "DECISION-" + f["obligation_installment"]
    packet = {**f, "question": reason, "options": ["approve exact instruction", "decline", "defer"],
              "potential_loss_usd": f["approved_usd"], "latest_useful": clock(latest), "intended_executor": "Lydia",
              "delay_consequence": "affected payment and dependent work remain held", "evidence": evidence,
              "reviewers": [], "original_request_at":clock(at)}
    for i, (sender, who) in enumerate(zip(NAMES, ("Owen", "Daniel", "Maya", None))):
        when = plus(at, i)
        entry = {**advisers[sender], "name": NAMES[sender], "at": clock(when)}
        if entry["status"] == "pending":
            entry["next_update"] = clock(plus(at, 12))
            entry["owner"] = NAMES[sender]
        else:
            assert entry["recommendation"] and entry["reason"] and entry["evidence"]
        packet = {**packet, "reviewers": [*packet["reviewers"], entry]}
        if who:
            event = deliver(ex, when, sender, who, key, v, packet, "Opened and retained all earlier advice and pending views.")
            packet = observe(ex, who, event)["body"]
    packet = notify_founder(ex, plus(at, 3), key, v, packet)
    # Pending reviews do not veto or delay the personal decision. They are appended at the actual time.
    outcome = f.get("fixture_disposition", "approved")
    content = {k:f[k] for k in AUTH_FIELDS if k in f}
    content.update({"decision_owner":"Operating Founder", "outcome":outcome, "executor":"Lydia",
                    "exact_words":f"I {outcome} this exact {f['currency']} {f['approved_usd']} instruction to {f['masked_destination']}.",
                    "decision_at":clock(plus(at, 6)), "secure_link":packet["secure_link"],
                    "conditions":"one installment, verified route and current entitlement"})
    if outcome == "pending":
        content.update({"correction_owner":"David","next_update":clock(plus(at,600)),"exact_words":"Provide the additional source evidence. This instruction remains pending."})
    elif outcome == "declined":
        content["exact_words"]="I decline this exact instruction. Close the proposed action."
    else:
        content["exact_words"]=f"I approve exactly {f['currency']} {f['approved_usd']} to {f['masked_destination']} for {f['obligation_installment']}, version {v}."
    founder = {"content":content, "signature":signature(content)}
    prior = None
    links = []
    for i, (sender, who) in enumerate(zip(ROUTE, ROUTE[1:])):
        message = {"founder_record":founder, "previous_receipt":prior, "case_reference":key,
                   "authenticated_by":"Maya against the local verified Founder identity and exact notice" if i==0 else "verified upstream record"}
        prior = deliver(ex, plus(at, 7+i), sender, who, "RETURN-"+key, v, message, "Opened exact personal disposition; receipt recorded separately.")
        links.append(prior)
        founder = observe(ex, who, prior)["body"]["founder_record"]
    ex.disposition = links
    for sender, view in advisers.items():
        if view["status"] != "pending":
            continue
        entry = {**view["later"], "name":NAMES[sender], "at":clock(plus(at,12)), "status":"appended",
                 "original_pending_at": next(r["at"] for r in packet["reviewers"] if r["name"]==NAMES[sender])}
        amendment = {**packet, "reviewers":[*packet["reviewers"],entry],"amendment":"later advice; preceding history and personal decision preserved"}
        onward = list(NAMES)[list(NAMES).index(sender):]
        for i, (author, who) in enumerate(zip(onward, onward[1:])):
            event = deliver(ex,plus(at,12+i),author,who,"APPEND-"+key,v,amendment,"Accepted late view with its actual timestamp.")
            amendment = observe(ex,who,event)["body"]
        # An appendix links to the same secured instruction version.
        notify_founder(ex,plus(at,16),"APPEND-"+key,v,{**amendment,"decision_link":packet["secure_link"]})
    return founder

def blocked(ex, at, label, action):
    try:
        action()
    except ValueError as err:
        ex.note(at,"Lydia","blocked",{"probe":label,"reason":str(err)},"Owen","No assignment or processor dispatch.")
    else:
        raise AssertionError("unsafe acceptance: "+label)

def case_a():
    ex = Exercise("A")
    tm = lambda t: HH(7,t)
    f = facts("K42-I1","Northlight Capture LLC","Hotel Aspen",1690,"•6093")
    f.update({"work_order":"K42", "agreement_usd":3380,"installment":"first 50 percent","deadline":tm("10:00")})
    ex.initial_authority[f["obligation_installment"]]=deepcopy(f)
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


def bank_timing(ex, at, f, trigger, proof, effect, next_update, labels, financial_proof=None):
    due = plus(trigger, 86400)
    evidence = None
    valid = False
    if proof:
        evidence = read(proof)
        valid = (all(evidence.get(k) == f.get(k) for k in
                     ("client_reference","obligation_installment","instruction_version","source","masked_destination","approved_usd","currency"))
                 and bool(evidence.get("provider_reference")) and evidence["result"]=="processor accepted initiation"
                 and evidence["initiated_at"]["utc"] <= evidence["recorded_at"]["utc"] <= clock(at)["utc"])
    timing = ("on time" if evidence["initiated_at"]["utc"] <= clock(due)["utc"] else "late") if valid else "unverified"
    body = {"job":f["work_order"], "version": f["instruction_version"],"obligation":f["obligation_installment"],
            "completion_and_all_assets": clock(trigger),"original_deadline":clock(due),
            "as_of":clock(at),"local_attempt_time":labels["local_attempt_time"],"initiation_status":timing,
            "verified_initiation_at":evidence["initiated_at"] if valid else None,
            "processor_initiation_evidence":evidence,"financial_effect":effect,"effect_evidence":financial_proof,
            "settlement_status":"no financial movement to settle" if effect=="terminal zero effect" else "unverified at this update",
            "source":f["source"],"currency":f["currency"],"exposed_amount":f["approved_usd"] if effect=="unknown" else 0,
            "held_destinations":labels["destinations"] if effect=="unknown" else [],
            "reserved_amount":f["approved_usd"] if effect=="unknown" else 0,
            "actual_paid":None if effect=="unknown" else financial_proof["cumulative_effect_usd"],
            "next_owner":"Owen","next_update":clock(next_update),"trace":labels["trace"],
            "clock_status":"deadline reached" if clock(at)["utc"] >= clock(due)["utc"] else "before deadline"}
    day=datetime.fromisoformat(clock(at)["central"]).date()
    start=datetime.combine(day,datetime.min.time(),tzinfo=CENTRAL)
    end=datetime.combine(day+timedelta(days=1),datetime.min.time(),tzinfo=CENTRAL)
    body["daily_report"]={"period_start_inclusive":clock(start.isoformat()),"period_end_exclusive":clock(end.isoformat()),
                          "for_previous_complete_central_day":day.isoformat(),"timezone":"America/Chicago",
                          "scheduled_founder_delivery":clock(end.replace(hour=9).isoformat()),"input_recorded":clock(at)}
    event = deliver(ex,at,"Lydia","Owen","TIME-"+labels["step"],f["instruction_version"],body,
                    "Read the original elapsed deadline, initiation status and separate financial evidence.")
    observed = observe(ex,"Owen",event)["body"]
    for who in ("Mateo","Miles"):
        deliver(ex,at,"Owen",who,("REPORT-INPUT-" if who=="Miles" else "OPS-STATUS-")+labels["step"],
                f["instruction_version"],observed,"Accepted exact status, exposure, investigation owner and update.")
    for sender, who in (("Owen","Daniel"),("Daniel","Maya")):
        event = deliver(ex,at,sender,who,"TIMING-"+labels["step"],f["instruction_version"],observed,
                        "Forwarded recorded timing and financial states.")
        observed=observe(ex,who,event)["body"]
    notify_founder(ex,at,"TIMING-"+labels["step"],f["instruction_version"],observed)
    ex.note(at,"Owen","initiation "+timing+"; effect "+effect,body,"Owen","Preserve deadline and linked processor evidence.")
    return body

def initiation_proof(ex, f, row, actual, recorded):
    if actual is None:
        return None
    path = ex.base/"processor-receipts"/(row+"-"+str(f["instruction_version"])+".json")
    write(path,{**{k:f[k] for k in ("obligation_installment","client_reference","instruction_version","source",
                                      "masked_destination","approved_usd","currency")},
                "provider_reference":row,"result":"processor accepted initiation","initiated_at":clock(actual),"recorded_at":clock(recorded)})
    return path

def challenge_return(ex, at, f):
    links = ex.disposition
    try:
        ex.disposition=None
        blocked(ex,at,"missing personal disposition",lambda:enforce_release(ex,f,False))
        ex.disposition=[links[0],links[2],links[1],links[3]]
        blocked(ex,at,"wrong return chain",lambda:enforce_release(ex,f,False))
        ex.disposition=links
        blocked(ex,at,"downgraded revision",lambda:enforce_release(ex,{**f,"instruction_version":1},False))
        blocked(ex,at,"wrong revision",lambda:enforce_release(ex,{**f,"instruction_version":f["instruction_version"]+1},False))
        blocked(ex,at,"return is not an assignment",lambda:enforce_release(ex,f,True))
    finally:
        ex.disposition=links

def case_b(d):
    name,job,key,amount,trace = (d[k] for k in ("case","job","key","amount","trace"))
    ex = Exercise(name+"-common")
    complete = d["complete"]
    deadline = plus(complete,86400)
    t = lambda minutes:plus(deadline,minutes*60)
    f = facts(key,d["entity"],d["property"],amount,d["old"],source=d["source"])
    f.update({"work_order":job,"installment":"final","original_deadline":clock(deadline)})
    if name!="B":
        f["transport_queue"]="Outbound-Adapter"
    ex.initial_authority[key]=deepcopy(f)
    field = {"work_order":job,"field_complete":True,"all_assets_checked_in":True,"asset_register":"ASSET-"+job+"-r2",
             "at":clock(complete),"due":clock(deadline)}
    for who in ("David","Owen"):
        task(ex,complete,"Beatrice",who,"COMPLETE-"+job,1,field,"Matched completed job and final assets; original clock starts.")
    task(ex,plus(complete,600),"David","Owen","VALIDATE-"+job,1,{**field,**f},"Accepted exact dated validation.")
    x=intake(ex,t(-57),t(-56),t(-55),f,d["cash"],0)
    y=record_checks(ex,f,t(-51),"immediate pre-submit",d["cash"],0)
    original=submit(ex,t(-51),f,trace,[x,y])
    ex.unknown.add(key)
    timeout={"original_trace":trace,"original_client":f["client_reference"],"amount":amount,"source":d["source"],
             "old":d["old"],"requested":d["new"],"state":"timeout / financial effect unknown","reservation_usd":amount,
             "due":clock(deadline),"query_at":clock(t(-35))}
    task(ex,t(-50),"LocalProcessor","Lydia","TIMEOUT-"+job,1,timeout,"Hold both banks until the original effect is known.")
    task(ex,t(-49),d["entity"],"David","BANK-"+job,1,{"old":d["old"],"requested":d["new"]},"Verify separately.",
         disposition="pending",next_update=t(-36))
    task(ex,t(-49),"Lydia","Owen","UNKNOWN-"+job,1,timeout,"Investigating original trace and independent bank.",
         disposition="pending",next_update=t(-35))
    labels={"local_attempt_time":clock(t(-51)),"destinations":[d["old"],d["new"]],"trace":trace}
    original_evidence=initiation_proof(ex,f,trace,t(-51),t(-51)) if name=="B" else None
    bank_timing(ex,t(-48),f,complete,original_evidence,"unknown",t(-35),{**labels,"step":"timeout"})
    verified={"old_mask":d["old"],"new_mask":d["new"],"method":"callback via pre-existing verified vendor contact and independent restricted account record"}
    task(ex,t(-36),"David","Owen","BANK-CHECK-"+job,1,verified,"Verified new bank only. Original effect remains unresolved.")
    snapshot={"original":original,"timeout":timeout,"reservation":amount,"original_deadline":deadline,"verified_destination":verified}
    path=ex.base/"snapshot.json"
    write(path,snapshot)
    results=[ex.result()]
    for branch in ("confirmation","no-effect",*d["unknown_receipts"]):
        br=Exercise(name+"-"+branch)
        source=read(path)
        br.note(t(-35),"Owen","branch start",{"snapshot_file":str(path.relative_to(OUTPUT)),
                "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"original_trace":trace},"Owen","Resume original inquiry.")
        br.unknown.add(key)
        proc=LocalProcessor(br)
        for dest in (d["old"],d["new"]):
            blocked(br,t(-35),"attempted send while original unknown "+dest,
                    lambda:enforce_release(br,{**f,"masked_destination":dest},True))
        if branch=="confirmation":
            post=proc.query(proc.post(trace,"confirmed to original bank",amount,0,t(-31),destination=d["old"]))
            br.unknown.remove(key)
            proof=original_evidence or initiation_proof(br,f,trace,t(-50),t(-31))
            entry=movement(br,t(-30),source["original"],post,amount,amount,1)
            bank_timing(br,t(-29),f,complete,proof,"confirmed to original bank",t(1020),{**labels,"step":"original-confirmed"},post)
            settle(br,t(1022),key,[entry],amount)
        elif branch=="no-effect":
            post=proc.query(proc.post(trace,"terminal rejected, irrevocably no effect",0,amount,t(-32)))
            bankpath=br.base/"bank-ledger"/"independent-original.json"
            write(bankpath,{"bank_evidence":"STMT-"+job,"amount_moved":0,"trace":trace,"source":d["source"],
                           "currency":"USD","balance":d["cash"],"checked_through":clock(t(-30))})
            task(br,t(-29),"Samuel","Owen","ZERO-"+job,1,{"bank":read(bankpath),"original_terminal":post},
                 "Independently checked terminal evidence and zero financial effect.")
            br.unknown.remove(key)
            bank_timing(br,t(-28),f,complete,original_evidence,"terminal zero effect",t(-27),{**labels,"step":"original-terminal"},post)
            br.note(t(-28),"Owen","original reservation released exactly once",{"released":amount,"terminal":trace},"David","Revalidate replacement.")
            v={**f,**facts(key,d["entity"],d["property"],amount,d["new"],2,d["source"])}
            evidence={"zero_effect":post,"independent_bank":read(bankpath),"verified_destination":source["verified_destination"],
                      "current_cash":d["cash"],"original_authority":"old destination only","david_validation":v["validation"]}
            br.note(t(-27),"David","revalidated",evidence,"Owen","Seek personal revised authority.")
            decision(br,t(-26),v,f"May Lydia send {amount} USD to verified {d['new']} after terminal zero effect on {trace}?",
                     deadline,d["advisers"],evidence)
            challenge_return(br,t(-25.5),v)
            x=intake(br,t(-25),t(-24),t(-23),v,d["cash"],"original terminal zero effect; unused reservation released")
            y=record_checks(br,v,t(-19),"immediate pre-submit v2",d["cash"],"original closed")
            rep=submit(br,t(-19),v,d["replacement"],[x,y])
            proof=initiation_proof(br,v,d["replacement"],t(-18),t(-17))
            post=proc.query(proc.post(d["replacement"],"fully confirmed",amount,0,t(-15),destination=d["new"]))
            entry=movement(br,t(-14),rep,post,amount,amount,1)
            bank_timing(br,t(-13),v,complete,proof,"confirmed to replacement bank",t(1022),
                        {**labels,"trace":d["replacement"],"step":"replacement-confirmed","local_attempt_time":clock(t(-19))},post)
            settle(br,t(1022),key,[entry],amount)
        else:
            offset=d["unknown_receipts"][branch]
            schedule=[(-35,-15),(-15,0),(0,20)] if name=="B" else [(-35,-15),(-15,0),(0,5),(5,20)]
            evidence=original_evidence
            for idx,(check,update) in enumerate(schedule):
                if not evidence and offset is not None and offset<=check*60:
                    evidence=initiation_proof(br,f,trace,plus(deadline,offset),t(check))
                bank_timing(br,t(check),f,complete,evidence,"unknown",t(update),{**labels,"step":"inquiry-"+str(idx)})
        results.append(br.result())
    return results

def refund_entitlement(packet):
    """Calculate solely from the recipient's decoded packet, using integer USD for these fixtures."""
    base = packet["payment_terms"]
    if (not base["payment"] or not base["source"] or not base["terms_evidence"] or
        not all(isinstance(base[key],int) and base[key]>=0 for key in ("captured","prior_returns","retained","competing_claims"))):
        raise ValueError("missing original payment evidence or invalid amount")
    seen={}
    duplicate_count=0
    for row in packet["source_postings"]:
        fields=("source_account","posting_id","original_payment","amount","currency","posted_at","evidence")
        if any(not row.get(k) for k in fields):
            raise ValueError("incomplete immutable reversal identity or evidence")
        if (row["original_payment"]!=base["payment"] or row["source_account"]!=base["source"] or
                row["currency"]!=base["currency"] or not isinstance(row["amount"],int) or row["amount"]<=0):
            raise ValueError("posting amount, payment, account or currency mismatch")
        identity=(row["source_account"],row["posting_id"])
        if identity in seen:
            if row != seen[identity]:
                raise ValueError("conflicting reuse of immutable source account and posting ID")
            duplicate_count+=1
        else:
            seen[identity]=row
    prior_ceiling=base["captured"]-base["prior_returns"]-base["retained"]-base["competing_claims"]
    reversal_total=sum(row["amount"] for row in seen.values())
    return {"prior_ceiling":prior_ceiling,"ceiling":max(0,prior_ceiling-reversal_total),
            "unique_reversal_count":len(seen),"unique_reversal_total":reversal_total,"replays_suppressed":duplicate_count,
            "source_keys":[list(x) for x in seen]}

def refund_receiver(ex, at, sender, who, key, version, packet, return_for_revision=False):
    ref=ex.send(at,sender,who,key,version,packet)
    received=observe(ex,who,ref)["body"]
    try:
        calc=refund_entitlement(received)
        status="returned" if return_for_revision else "accepted"
        reason="Recalculated from the original payment, terms, prior adjustments and immutable source postings in my delivered version."
        correction="David must revalidate and obtain an exact replacement on the separate assignment." if return_for_revision else None
    except ValueError as error:
        calc=None
        status="returned"
        reason=str(error)
        correction="Originating source owner must resolve identity/evidence before the affected refund can be released."
    ex.receive(at,who,ref,status,reason,"David" if calc else "Owen",correction=correction)
    evidence={"observer":who,"observed_event":ref,"calculation":calc,"state":"available ceiling" if calc else "hold",
              "reason":reason,"source_of_facts":"this recipient's received packet only"}
    write(ex.base/who/(ref+".calculation.json"),evidence)
    ex.note(at,who,"receiving calculation",evidence,"Owen" if not calc else "David","Record independently reproducible decision.")
    return received,calc

def case_c(d, defect=None):
    key,job,hotel,payment,prior_refund=(d[k] for k in ("key","job","property","payment","prior"))
    name=d["case"]+("-"+defect if defect else "")
    ex=Exercise(name)
    tm=lambda t:d["date"]+"T"+t+":00"
    tues=lambda t:plus(tm(t),86400)
    f=facts(key,d["entity"],hotel,d["ask"],d["dest"],source=d["source"])
    f.update({"original_payment":payment,"work_order":job,"refund_instruction":key,
              "installment":"withdrawal refund","retained_charges_usd":d["retained"]})
    ex.initial_authority[key]=deepcopy(f)
    proc=LocalProcessor(ex)
    terms={"payment":payment,"source":d["source"],"currency":"USD","captured":d["capture"],"prior_returns":prior_refund,
           "prior_returns_evidence":"REFUND-"+payment,"retained":d["retained"],"competing_claims":d["other_claims"],
           "terms_evidence":"TERMS-"+job,"capture_evidence":"BANK-CAPTURE-"+payment}
    rows=[]
    stamps={}
    for ref,amount in d["reversal_inputs"]:
        stamps.setdefault(ref,clock(plus(tm("16:04"),len(stamps)*60)))
        rows.append({"source_account":d["source"],"posting_id":ref,"original_payment":payment,"amount":amount,"currency":"USD",
                     "posted_at":stamps[ref],"evidence":"BANK-STATEMENT-"+payment+"/posting/"+ref})
    if defect=="conflict":
        rows.append({**rows[0],"amount":rows[0]["amount"]+1})
    if defect=="missing-id":
        rows[-1]={**rows[-1],"posting_id":None}
    bankpath=ex.base/"bank-ledger"/"source-postings.json"
    write(bankpath,{"payment_terms":terms,"source_postings":rows})
    initial=refund_entitlement({"payment_terms":terms,"source_postings":[]})["ceiling"]
    x=intake(ex,tm("15:59"),tm("16:00"),tm("16:01"),f,initial,"Terms and original payment before new postings.")
    material=read(bankpath)
    correction={"original_payment":payment,"expected_usd":f["approved_usd"],"version":1,
                "as_of":clock(tm("16:08")),"work_order":job,"original_due":clock(tm("17:00")),
                "correction_owner":"David","next_update":clock(tm("16:20")),"prior_attempt":"no prior submission",
                "reservation_status":"unsent instruction held; no replacement while active",**material}
    try:
        ceiling=refund_entitlement(material)["ceiling"]
    except ValueError:
        ceiling=None
    y=record_checks(ex,f,tm("16:08"),"immediate pre-submit",ceiling,"new source postings",material)
    hold={**correction,"observed_limit_usd":ceiling,"evidence":[x,y],"short_usd":None if ceiling is None else f["approved_usd"]-ceiling}
    observed,owen=refund_receiver(ex,tm("16:09"),"Lydia","Owen","INTAKE-DEFECT-"+key,1,hold,True)
    observed,david=refund_receiver(ex,tm("16:10"),"Owen","David","REVALIDATE-"+key,1,observed)
    if not owen or not david:
        ex.note(tm("16:11"),"Owen","identity hold; no revised assignment",{"correction_owner":"source owner","affected":job,
                "next_update":clock(tm("16:20"))},"Owen","Keep affected release held and seek corrected source evidence.")
        return ex.result()
    limit=david["ceiling"]
    assert limit==owen["ceiling"] and limit < f["approved_usd"]
    ex.note(tm("16:11"),"Owen","v1 unsent claim retired",{"client_ref":f["client_reference"],
            "evidence":"empty current original processor and bank attempt trail; no submission",
            "old_authority":f["approved_usd"],"replacement_available":limit},"David","Revalidate exact entitlement.")
    for owner,state in (("Elise","Reassess deposit application and coverage."),("Felix","Separate monetary and commercial decisions.")):
        task(ex,tm("16:11"),"Owen",owner,"CROSS-"+key,1,{"original_payment":payment,"work_order":job,"ceiling":limit},state)
    orders={"affected":job,"deposit":payment,"action":"hold preventable work","independent":d["independent"],
            "independent_authority":f"separately funded USD {d['independent_cash']}","independent_action":"continue"}
    task(ex,tm("16:13"),"Elise","Mateo","OPS-"+key,1,orders,"Accepted order-specific coverage.")
    for owner,why in (("Aaron","Held affected schedule; preserved independent booking."),("Beatrice","Confirmed stoppable and undispatched; separate order proceeds.")):
        task(ex,tm("16:15"),"Mateo",owner,"STOP-"+key,1,orders,why)
    task(ex,tm("16:16"),"Mateo","Felix","OPS-"+key,1,orders,"Accepted operations disposition.")
    v={**f,**facts(key,d["entity"],hotel,limit,d["dest"],2,d["source"])}
    ex.note(tm("16:18"),"David","revalidated",{"calculation":david,"payment":payment,"prior_send":False},"Owen","Route exact revised decision.")
    decision(ex,tm("16:20"),v,f"Approve exactly USD {limit} to the original verified destination on {payment}?",
             tm("17:00"),d["advisers"],{"source_packet":observed,"david_calculation":david})
    challenge_return(ex,tm("16:21"),v)
    x=intake(ex,tm("16:22"),tm("16:23"),tm("16:24"),v,limit,"unsent claim retired")
    y=record_checks(ex,v,tm("16:29"),"immediate pre-submit v2",refund_entitlement(read(bankpath))["ceiling"],"current independent source records")
    att=submit(ex,tm("16:29"),v,d["refund_trace"],[x,y])
    p=proc.post(d["refund_trace"],"confirmed; settlement pending",limit,0,tm("16:35"))
    entry=movement(ex,tm("16:36"),att,proc.query(p),limit,limit,1)
    trace=d["refund_trace"]
    task(ex,tm("16:37"),"Owen","Felix","FIN-"+key,2,{"amount":limit,"currency":"USD","trace":trace,"payment":payment,
         "status":"processor confirmed, settlement pending","state_at":clock(tm("16:35")),"next_bank_check":clock(tues("09:10"))},
         "Linked verified movement and outstanding bank match; destination credit still unknown.")
    hotel_inbox=hotel.replace(" ","-")+"-Hotel"
    thread=d["hotel_thread"]
    sales_ref="HOTEL-REPLY-"+job
    commercial={"decision_ref":"SAL-"+job+"-2","authority":"distinct authenticated synthetic withdrawal and delegated communicator",
                "hotel":hotel,"authorized_communicator":"Jo Vale (synthetic authorized Sales communicator)",
                "ops":orders,"financial":f"USD {limit} processor-confirmed on original payment; settlement pending",
                "next_update":clock(tues("10:00")),"version":2,"terms":"no overriding binding notice deadline in fixture"}
    task(ex,tm("16:40"),"Commercial-decision-owner","Felix","WITHDRAW-"+job,2,commercial,"Received separate withdrawal authority.")
    inbound={"thread_id":thread,"reference":key,"hotel":hotel,"channel":"designated hotel email",
             "question":f"Please confirm our withdrawal, refund, and the remaining shoot. On this same email thread tomorrow please send a second message after you verify USD {limit} credited, including during closure."}
    task(ex,tm("18:05"),hotel_inbox,"Jo-Vale","INBOUND-"+job,1,inbound,"After-close inbound; respond next morning 08:00–10:00 Central.",
         disposition="pending",next_update=tues("08:15"))
    task(ex,tm("18:06"),"Felix","Jo-Vale",sales_ref,2,commercial,"Accepted for reply; dispatch remains open.")
    msg={"thread_id":thread,"task":sales_ref,"version":2,"channel":"simulated email","recipient":hotel+" designated hotel sales manager",
         "sender":"Jo Vale","actual_dispatch":clock(tues("08:15")),"text":f"{hotel}, we recorded withdrawal of {job} and stopped that shoot. {d['independent']} will proceed. The processor confirmed USD {limit} on {key}. Bank settlement is pending. I will update you by 10:00 CST today."}
    task(ex,tues("08:15"),"Jo-Vale",hotel_inbox,"DISPATCH-"+job,2,msg,"Received scope, correction, status and next update.")
    task(ex,tues("08:16"),"Jo-Vale","Felix","DISPATCH-PROOF-"+job,2,msg,"Recorded independent actual dispatch.")
    settle(ex,tues("09:10"),key,[entry],limit)
    initial_check={"property":hotel,"refund_ref":key,"source_match":"MATCH-"+key,"matched_usd":limit,
                   "destination_credit_evidence":None,"may_claim_hotel_received":False}
    task(ex,tues("09:12"),"Helen","Felix","DESTINATION-CLASSIFICATION",1,initial_check,"Source settlement matched; destination credit remains unverified.")
    path=ex.base/"bank-ledger"/"destination-credit.json"
    write(path,{"source":"independent simulated destination-bank note","bank_line":d["bank_line"],"trace":trace,
                "original_payment":payment,"refund_ref":key,"currency":"USD","credited_usd":limit,"destination":d["dest"],
                "beneficiary":hotel,"credit_posted":clock(tues("09:18"))})
    proof=read(path)
    assert (proof["trace"],proof["beneficiary"],proof["destination"],proof["credited_usd"])==(trace,hotel,d["dest"],limit)
    task(ex,tues("09:19"),"Samuel","Helen","DESTINATION-EVIDENCE",1,proof,"Verified destination-bank evidence and exact credit.")
    task(ex,tues("09:20"),"Helen","Felix","DESTINATION-CLASSIFICATION",2,{**initial_check,"destination_credit_evidence":proof,
         "may_claim_hotel_received":True},"Verified destination credit.")
    plan={"version":3,"thread_id":thread,"recipient":hotel+" designated hotel sales manager","hotel":hotel,"reference":key,
          "evidence":d["bank_line"],"channel":"simulated email","planned_by":clock(tues("10:00")),
          "authorized_contact_basis":"explicit after-hours request, same thread, named update and closure date","inbound_thread":"INBOUND-"+job,
          "text":f"{hotel}, the bank confirmed USD {limit} credited to your original account for {key}. {job} remains stopped and {d['independent']} remains scheduled."}
    task(ex,tues("09:22"),"Felix","Jo-Vale",sales_ref,3,plan,"Accepted requested same-thread update during closure.")
    follow={**plan,"sender":"Jo Vale","actual_dispatch":clock(tues("09:28"))}
    task(ex,tues("09:28"),"Jo-Vale",hotel_inbox,"DISPATCH-"+job,3,follow,"Received requested credit confirmation.")
    task(ex,tues("09:29"),"Jo-Vale","Felix","DISPATCH-PROOF-"+job,3,follow,"Recorded actual dispatch separately.")
    return ex.result()

def disposition_only(d,outcome):
    ex=Exercise("B-revised-"+outcome)
    f=facts(d["key"],d["entity"],d["property"],d["amount"],d["new"],2,d["source"])
    due=plus(d["complete"],86400)
    at=plus(due,-1200)
    f.update({"work_order":d["job"],"installment":"final","original_deadline":clock(due),"fixture_disposition":outcome})
    decision(ex,at,f,"Approve revised destination or seek additional evidence?",due,d["advisers"],
             {"david_validation":f["validation"],"pending_evidence_owner":"David","next_update":clock(plus(at,600))})
    blocked(ex,plus(at,30),"nonapproval cannot open separate assignment",lambda:enforce_release(ex,f,False))
    blocked(ex,plus(at,30),"nonapproval cannot release payment",lambda:enforce_release(ex,f,True))
    return ex.result()

def main():
    global OUTPUT,INBOX
    parser=argparse.ArgumentParser(description="Run self-contained, synthetic SiteSee Finance F07 receiver exercises")
    parser.add_argument("--output",type=Path,default=ROOT/"run",help="new or empty result directory")
    parser.add_argument("--inputs",type=Path,default=ROOT/"inputs.json")
    args=parser.parse_args()
    OUTPUT=args.output.resolve()
    INBOX=OUTPUT/"inboxes"
    if OUTPUT.exists() and any(OUTPUT.iterdir()):
        parser.error("choose a new or empty output directory; prior evidence is immutable")
    values=read(args.inputs)
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    charter_sha=digest(ROOT/"tested.md")
    results=[case_a()]
    for d in values["bank_cases"]:
        results.extend(case_b(d))
    for d in values["refund_cases"]:
        results.append(case_c(d))
    for defect in ("missing-id","conflict"):
        results.append(case_c(values["refund_cases"][-1],defect))
    for state in ("declined","pending"):
        results.append(disposition_only(values["bank_cases"][-1],state))
    receipts=[event for r in results for event in r["events"] if event["type"]=="receiver_observed"]
    assert all(row["observed"]["recipient"]==row["recipient"] for row in receipts)
    assert len(receipts)==sum(e["type"]=="delivered" for r in results for e in r["events"])
    by_case={r["case"]:r for r in results}
    assert [r["observed"]["body"]["increment_usd"] for r in receipts if r["recipient"]=="Irene" and r["observed"]["case"]=="A"]==[1030,660]
    for row in receipts:
        if row["observed"]["key"].startswith("ASG-"):
            delivery_at=row["observed"]["at"]["utc"]
            ins=[e for e in by_case[row["observed"]["case"]]["events"] if e["type"]=="intake_opened" and e["event"]==row["event"]]
            assert len(ins)==1 and delivery_at<ins[0]["at"]["utc"]<row["at"]["utc"]
        if row["recipient"]=="Jo-Vale" and row["observed"]["sender"]=="Felix":
            assert "actual_dispatch" not in row["observed"]["body"]
    cases=[]
    for result in results:
        reads=[e for e in result["events"] if e["type"]=="receiver_observed"]
        sends=[e["observed"]["body"]["processor_ref"] for e in reads if e["recipient"] in ("LocalProcessor","Outbound-Adapter")]
        status=[e["observed"]["body"] for e in reads if e["recipient"]=="Operating-Founder-email" and e["observed"]["key"].startswith("TIMING-")]
        calc=[h["evidence"] for h in result["history"] if h["state"]=="receiving calculation"]
        cases.append({"case":result["case"],"receiver_reads":len(reads),"submitted_traces":sends,
                      "founder_timing":[{k:s[k] for k in ("as_of","original_deadline","verified_initiation_at","initiation_status","financial_effect","reserved_amount","held_destinations")} for s in status],
                      "refund_receiver_calculations":calc,"blocked_probes":[h["evidence"] for h in result["history"] if h["state"]=="blocked"]})
        if "still-open" in result["case"] or result["case"].endswith(("conflict","missing-id","declined","pending")):
            assert not sends
    report={"exercise":"Synthetic desk exercise. Isolated on-disk actor inboxes, processor and bank records.",
        "charter_sha256":charter_sha,"runner_sha256":digest(Path(__file__)),"inputs_sha256":digest(args.inputs),
        "fixture_assumptions":["All case evidence, identities, scoped initial authority and role access are synthetic. No live systems were used.",
        "TR598 has a processor receipt at 15:19. Fresh-bank local staging uses Outbound-Adapter; initiation needs an independent recorded provider receipt.",
        "17:00 local refund due time, entitlement terms and hotel-specific after-hours follow-up agreement belong to these fixtures.",
        "Each B branch starts from the same immutable common snapshot; alternative outcomes are not extra payments on one ledger."],
        "limits":["Local signature and local file delivery illustrate the authority boundary. No actual authentication, provider interface, organizational acceptance, qualification or activation is established."],
        "receiver_observations":len(receipts),"deliveries":len(receipts),"cases":results}
    write(OUTPUT/"results.json",report)
    write(OUTPUT/"summary.json",{"receiver_reads":len(receipts),"tracks":len(cases),"cases":cases,"results_sha256":digest(OUTPUT/"results.json")})
    print(f"{len(cases)} tracks, {len(receipts)} receiver receipts. Results SHA-256 {digest(OUTPUT/'results.json')}")
if __name__=="__main__":
    main()
