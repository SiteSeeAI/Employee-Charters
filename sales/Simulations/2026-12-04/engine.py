"""Local, durable reference for the three approved Sales scenarios."""

import json
import sqlite3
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
            db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS current_state (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO current_state VALUES (1, ?)", (json.dumps(blank_state()),))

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
                    action_id = json.dumps([kind, subject, key])
                    db.execute("INSERT OR IGNORE INTO actions VALUES (?, ?)", (action_id, json.dumps(action)))

                self._apply(state, data, emit)
                db.execute("UPDATE current_state SET payload=? WHERE id=1", (json.dumps(state),))
        return self.snapshot()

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
        elif kind == "customer_signed":
            agreements = state["agreements"]
            if subject in agreements:
                if agreements[subject]["version"] != event["version"]:
                    emit("decline_version", subject, event["id"], version=event["version"])
                return
            agreements[subject] = {
                "version": event["version"], "received": event["time"], "signatures": {},
                "reminder_count": 0,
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
        if "Founder" not in record["signatures"]:
            elapsed_hours = (now - received) // timedelta(hours=1)
            for hour in range(record["reminder_count"] + 1, elapsed_hours + 1):
                due = received + timedelta(hours=hour)
                emit("remind_founder", subject, hour, due=due.isoformat())
                record["reminder_count"] = hour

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
