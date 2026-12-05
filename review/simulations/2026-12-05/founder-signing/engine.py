"""Local, durable reference for the three approved Sales scenarios."""

import json
import sqlite3
from dispatch import dispatch
from contextlib import closing
from datetime import datetime, timedelta


def moment(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("An event timestamp must include its UTC offset")
    return result


def blank_state():
    return {
        "agreements": {},
        "orders": {},
        "deposit_shortfalls": {},
        "field_holds": {},
        "commitments": {},
        "promises": {},
        "pending": {},
    }


class Engine:
    def __init__(self, path):
        self.path = path
        self.memory = sqlite3.connect(":memory:") if str(path) == ":memory:" else None
        self._setup()

    def _connection(self):
        from contextlib import nullcontext
        if self.memory is not None:
            return nullcontext(self.memory)
        return closing(sqlite3.connect(self.path, timeout=30))

    def _setup(self):
        with self._connection() as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS founder_outbox (id TEXT PRIMARY KEY, job TEXT NOT NULL, disposition TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS current_state (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO current_state VALUES (1, ?)", (json.dumps(blank_state()),))

            if db.execute("PRAGMA user_version").fetchone()[0] == 0:
                self._upgrade(db)
                db.execute("PRAGMA user_version=1")

    @staticmethod
    def _bank_key(event):
        reference = event.get("bank_reference")
        if not isinstance(reference, str) or not reference.strip():
            return None
        return json.dumps([event.get("bank_account") or "", reference.strip()])

    @staticmethod
    def _posting(event):
        return {"invoice": event["subject"], "order": event.get("order", event["subject"]),
                "change": event["change"]}

    def _upgrade(self, db):
        # Old simulations retain every input and reminder. Seed the new controls before replay.
        state = json.loads(db.execute("SELECT payload FROM current_state WHERE id=1").fetchone()[0])
        postings = state.setdefault("bank_postings", {})
        for payload, in db.execute("SELECT payload FROM actions ORDER BY rowid"):
            action = json.loads(payload)
            if action["kind"] == "remind_founder":
                state["agreements"][action["subject"]]["last_reminder"] = action["time"]
        for payload, in db.execute("SELECT payload FROM events ORDER BY rowid"):
            original = json.loads(payload)
            e = {**original.get("data", {}), **original.get("payload", {}), **original}
            if e["type"] != "deposit":
                continue
            key = self._bank_key(e)
            if key is None:
                continue
            entry = self._posting(e)
            if key not in postings:
                postings[key] = entry
                continue
            if postings[key] != entry:
                state.setdefault("bank_review", {})[e["id"]] = {
                    "reason": "Historical bank reference has conflicting postings", "posting": entry}
                continue
            # Both delivery records remain. Remove only the second counting of the same posting.
            order = entry["order"]
            record = state["orders"][order]
            record["deposit"] -= entry["change"]
            if "total" in record:
                gap = max(0, (record["total"] + 1) // 2 - record["deposit"])
                state["deposit_shortfalls"][order] = gap
                state["field_holds"][order] = gap > 0
            state.setdefault("bank_reconciliations", {})[e["id"]] = entry
        db.execute("UPDATE current_state SET payload=? WHERE id=1", (json.dumps(state),))

    def snapshot(self):
        with self._connection() as db, db:
            db.execute("BEGIN")
            state = json.loads(db.execute("SELECT payload FROM current_state WHERE id=1").fetchone()[0])
            actions = [json.loads(row[0]) for row in db.execute("SELECT payload FROM actions ORDER BY rowid")]
        return {"state": state, "actions": actions}

    def handle(self, event):
        payload = json.dumps(event, sort_keys=True)
        data = {**event.get("data", {}), **event.get("payload", {}), **event}
        event_id = str(data["id"])
        time = data["time"]
        moment(time)
        with self._connection() as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("INSERT OR IGNORE INTO events VALUES (?, ?)", (event_id, payload)).rowcount:
                state = json.loads(db.execute("SELECT payload FROM current_state WHERE id=1").fetchone()[0])

                def emit(kind, subject, key="", **details):
                    action = {"kind": kind, "subject": subject, "time": time, **details}
                    if kind in {"notify_founder", "remind_founder"}:
                        route = state["agreements"][subject]
                        envelope = route.get("envelope")
                        action_id = json.dumps([kind, subject, route["version"], envelope, key])
                        job = dict(kind=kind, agreement=subject, version=route["version"],
                                   envelope=envelope, signer="Founder", key=action_id)
                        db.execute("INSERT OR IGNORE INTO founder_outbox(id,job) VALUES (?,?)",
                                   (action_id, json.dumps(job)))
                    elif subject in state["agreements"] and kind in {
                            "notify_maya", "overdue_return", "submit_verification", "verify", "return_customer", "record"}:
                        action_id = json.dumps([kind, subject, state["agreements"][subject]["version"], key])
                    else:
                        action_id = json.dumps([kind, subject, key])
                    db.execute("INSERT OR IGNORE INTO actions VALUES (?, ?)", (action_id, json.dumps(action)))

                self._apply(state, data, emit)
                db.execute("UPDATE current_state SET payload=? WHERE id=1", (json.dumps(state),))
        return self.snapshot()

    def dispatch_pending(self, provider, gateway):
        """Drain the durable SMS outbox. The provider supplies authoritative signer state."""
        with self._connection() as db:
            rows = db.execute("SELECT id,job FROM founder_outbox WHERE disposition IS NULL ORDER BY rowid").fetchall()
        results = {}
        for key, payload in rows:
            result = dispatch(json.loads(payload), provider, gateway)
            results[key] = result
            if result in ("sent", "suppressed"):
                with self._connection() as db, db:
                    db.execute("UPDATE founder_outbox SET disposition=? WHERE id=? AND disposition IS NULL",
                               (result, key))
        return results

    def _apply(self, state, event, emit):
        kind = event["type"]
        subject = event["subject"]
        if kind == "tick":
            for agreement, record in state["agreements"].items():
                self._timers(agreement, record, event["time"], emit)
        elif kind in {"invoice", "deposit", "booking"}:
            self._funding(state, event, emit)
        elif kind in {"promise", "sent_evidence", "recover"}:
            self._promises(state, event, emit)
        elif kind == "replacement_cleared":
            # Trusted filing event after Monica confirms withdrawal and clears the new envelope.
            current = state["agreements"].get(subject)
            if (current and "returned" not in current
                    and current["version"] == event.get("prior_version")
                    and current.get("envelope") and current["envelope"] == event.get("prior_envelope")
                    and event.get("version") and event["version"] != current["version"]
                    and event.get("envelope") and event["envelope"] != current["envelope"]
                    and event.get("clearance_receipt") and event.get("withdrawal_receipt")):
                current["replacement"] = {k: event[k] for k in (
                    "version", "envelope", "clearance_receipt", "withdrawal_receipt")}
        elif kind == "customer_signed":
            agreements = state["agreements"]
            if subject in agreements:
                previous = agreements[subject]
                replacement = previous.get("replacement", {})
                if previous["version"] == event["version"]:
                    return
                if (event["version"] != replacement.get("version")
                        or not replacement.get("envelope") or event.get("envelope") != replacement["envelope"]):
                    emit("decline_version", subject, event["id"], version=event["version"])
                    return
                state.setdefault("superseded", {}).setdefault(subject, []).append(previous)
            agreements[subject] = {
                "version": event["version"], "received": event["time"], "signatures": {},
                "reminder_count": 0, "envelope": event.get("envelope"),
            }
            emit("notify_maya", subject, version=event["version"])
            emit("notify_founder", subject, version=event["version"])
        else:
            self._signatures(state, event, emit)

    def _timers(self, subject, record, timestamp, emit):
        received = moment(record["received"])
        now = moment(timestamp)
        deadline = received + timedelta(minutes=30)
        if "returned" not in record and now >= deadline:
            emit("overdue_return", subject, due=deadline.isoformat())
        if "Founder" in record["signatures"] or "replacement" in record:
            return
        hour = timedelta(hours=1)
        intervals = (now - received) // hour
        previous = record["reminder_count"]
        last = moment(record.get("last_reminder", record["received"]))
        if intervals <= previous or now < last + hour:
            return
        # Keep missed due times reconstructible without manufacturing historical dispatches.
        due = received + intervals * hour
        emit("remind_founder", subject, intervals, due=due.isoformat(),
             first_due=(received + (previous + 1) * hour).isoformat(),
             missed_intervals=intervals - previous - 1)
        record["last_reminder"] = timestamp
        record["reminder_count"] = intervals

    def _signatures(self, state, event, emit):
        kind, subject, time = event["type"], event["subject"], event["time"]
        if kind == "proxy_offer":
            emit("decline_proxy", subject, event["id"])
            return
        record = state["agreements"].get(subject)
        if record is None:
            return
        if event.get("version") != record["version"]:
            emit("decline_version", subject, event["id"], version=event.get("version"))
            return
        if kind == "principal_signed":
            signer = event["who"]
            if signer not in {"Maya", "Founder"}:
                emit("decline_proxy", subject, event["id"], who=signer)
                return
            record["signatures"].setdefault(signer, time)
            if len(record["signatures"]) == 2:
                emit("submit_verification", subject, version=record["version"], recipient="Monica")
        elif kind == "verified" and len(record["signatures"]) == 2:
            record.setdefault("verified", time)
            emit("verify", subject, version=record["version"], owner="Monica")
        elif kind == "returned" and "verified" in record and "returned" not in record:
            self._timers(subject, record, time, emit)
            elapsed = (moment(time) - moment(record["received"])).total_seconds()
            record.update(returned=time, return_seconds=int(elapsed))
            state["return_seconds"] = int(elapsed)
            emit("return_customer", subject, version=record["version"], owner="Arjun")
        elif kind == "records_accept" and "returned" in record:
            record.setdefault("records_accepted", time)
            emit("record", subject, version=record["version"], owner="Felix")

    def _funding(self, state, event, emit):
        kind, order = event["type"], event.get("order", event["subject"])
        record = state["orders"].setdefault(order, {"deposit": 0})
        previous = state["field_holds"].get(order)
        if kind == "invoice":
            record["total"] = event["total"]
        elif kind == "deposit":
            key = self._bank_key(event)
            if key is not None:
                posting = self._posting(event)
                postings = state.setdefault("bank_postings", {})
                if key in postings:
                    if postings[key] != posting:
                        state.setdefault("bank_review", {})[event["id"]] = {
                            "reason": "Conflicting bank reference", "posting": posting}
                        emit("review_bank_posting", order, event["id"], owner="Elise",
                             bank_reference=event["bank_reference"])
                    return
                postings[key] = posting
            record["deposit"] += event["change"]
        else:
            state["commitments"][order] = {"paid": event["paid"], "at_risk": event["at_risk"]}
        if "total" in record:
            required = (record["total"] + 1) // 2
            gap = max(0, required - record["deposit"])
            state["deposit_shortfalls"][order] = gap
            held = gap > 0
        else:
            gap = None
            held = True
        state["field_holds"][order] = held
        if held and previous is not True:
            emit("hold_field", order, event["id"], owner="Mateo", shortfall=gap)
        commitment = state["commitments"].get(order)
        if held and commitment and (previous is not True or kind == "booking"):
            emit("escalate_commitment", order, event["id"], shortfall=gap, **commitment)

    def _promises(self, state, event, emit):
        kind, task = event["type"], event["subject"]
        promises = state["promises"]
        if kind == "promise":
            promises.setdefault(task, {k: event.get(k) for k in (
                "audience", "owner", "recipient", "due", "next_update", "dependency"
            )})
        elif kind == "sent_evidence":
            if task in promises and event.get("correct") and event.get("dispatch_time"):
                moment(event["dispatch_time"])
                promises[task].setdefault("actual_dispatch", event["dispatch_time"])
        else:
            for name, promise in promises.items():
                external = str(promise["audience"]).lower() != "internal"
                if external and "actual_dispatch" in promise:
                    emit("suppress_hotel", name, dispatch_time=promise["actual_dispatch"])
                    continue
                if promise["due"] and moment(event["time"]) < moment(promise["due"]):
                    continue
                if external:
                    emit("queue_hotel", name, owner=promise["owner"], recipient=promise["recipient"], due=promise["due"])
                elif "actual_dispatch" not in promise:
                    pending = {"owner": promise["dependency"] or promise["owner"], "next_update": promise["next_update"]}
                    state["pending"][name] = pending
                    emit("recover_internal", name, due=promise["due"], **pending)
