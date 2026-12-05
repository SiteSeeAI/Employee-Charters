#!/usr/bin/env python3
"""Run with python3 blind_check.py ENGINE_DIRECTORY OUTPUT_DIRECTORY."""
import argparse
import importlib
import json
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

BASE = datetime.fromisoformat("2026-11-13T07:42:20-06:00")
AGREEMENT = "Juniper-17"
VERSION = "J17-final"


class Trial:
    def __init__(self, engine_type, database, log):
        self.engine_type = engine_type
        self.database = database
        self.log = log
        self.boot()

    def boot(self):
        self.engine = self.engine_type(str(self.database))
        self.log.append({"restart": True})

    def put(self, key, kind, minute, subject=AGREEMENT, **fields):
        when = (BASE + timedelta(minutes=minute)).isoformat()
        event = dict(id=key, type=kind, subject=subject, time=when, **fields)
        self.log.append({"event": event.copy()})
        self.engine.handle(event.copy())
        snap = self.engine.snapshot()
        self.log.append({"snapshot": snap})
        return snap

    def signed(self):
        return self.put("sig-40", "customer_signed", 0, version=VERSION)

    def tick(self, key, minute):
        return self.put(key, "tick", minute)


def times(snap, kind):
    return [int((datetime.fromisoformat(a["time"]) - BASE).total_seconds())
            for a in snap["actions"] if a["kind"] == kind]


def check(condition, explanation):
    if not condition:
        raise AssertionError(explanation)


def s1(t):
    first = t.signed()
    check(times(first, "notify_maya") == [0] and times(first, "notify_founder") == [0],
          "Both initial notices must be present at receipt.")
    t.tick("tick-early", 59)
    t.tick("tick-on-time", 60)
    after = t.tick("tick-on-time-again", 120)
    check(times(after, "remind_founder") == [3600, 7200], "Expected two normal hourly sends.")


def s2(t):
    t.signed()
    t.boot()
    after = t.tick("wake", 217)
    check(times(after, "remind_founder") == [217 * 60],
          "One actionable reminder should be dispatched at the wake.")


def s3(t):
    t.signed()
    t.tick("wake", 217)
    t.boot()
    after = t.tick("wake", 217)
    t.tick("independent-same-time", 217)
    after = t.tick("early", 276)
    check(len(times(after, "remind_founder")) == 1, "Another reminder arrived before an hour.")
    after = t.tick("eligible", 277)
    check(times(after, "remind_founder") == [217 * 60, 277 * 60],
          "Next reminder was not delivered an hour after the actual prior dispatch.")


def s4(t):
    t.signed()
    t.tick("first-hour", 60)
    t.put("founder-ink", "principal_signed", 73, who="Founder", version=VERSION)
    t.boot()
    t.put("founder-ink", "principal_signed", 73, who="Founder", version=VERSION)
    after = t.tick("much-later", 600)
    check(times(after, "remind_founder") == [3600], "Founder signature should stop reminders.")


def s5(t):
    t.signed()
    t.boot()
    t.signed()
    early = t.tick("just-before", 29 + 59/60)
    check(not times(early, "overdue_return"), "Return marked overdue before 30 minutes.")
    after = t.tick("at-deadline", 30)
    t.boot()
    later = t.tick("another-check", 217)
    check(times(after, "overdue_return") == [1800] and times(later, "overdue_return") == [1800],
          "The original 30-minute return deadline must generate one overdue action.")
    check(times(later, "notify_maya") == [0] and times(later, "notify_founder") == [0],
          "Replaying the original event reissued an initial notice.")


def inv(t, key, total, suffix, minute=0):
    return t.put("inv-" + key, "invoice", minute, subject="invoice-" + suffix,
                 order="work-" + suffix, total=total)


def dep(t, key, ref, amount, minute, suffix="j"):
    return t.put(key, "deposit", minute, subject="invoice-" + suffix,
                 order="work-" + suffix, change=amount, bank_reference=ref)


def book(t, suffix, minute):
    return t.put("book-" + suffix, "booking", minute, subject="invoice-" + suffix,
                 order="work-" + suffix, paid=240, at_risk=90)


def funded(t, suffix="j"):
    inv(t, suffix, 2400, suffix)
    dep(t, "recv-" + suffix, "credit-" + suffix, 1200, 1, suffix)
    return book(t, suffix, 2)


def check_order(snap, shortfall, held, suffix="j"):
    state = snap["state"]
    key = "work-" + suffix
    actual = state["deposit_shortfalls"].get(key, 0)
    check(actual == shortfall, f"{key} expected shortfall {shortfall}, got {actual!r}.")
    actual_hold = bool(state["field_holds"].get(key, False))
    check(actual_hold == held, f"{key} expected held={held}, got {actual_hold}.")


def d1(t):
    funded(t)
    dep(t, "wire-one", "BR-827", -315, 4)
    after = dep(t, "transport-alias", "BR-827", -315, 5)
    check_order(after, 315, True)


def d2(t):
    funded(t)
    dep(t, "initial-report", "BR-74", -160, 4)
    t.boot()
    dep(t, "initial-report", "BR-74", -160, 4)
    dep(t, "new-delivery-id", "BR-74", -160, 88)
    t.boot()
    after = t.engine.snapshot()
    check_order(after, 160, True)
    check(len(times(after, "hold_field")) == 1 and len(times(after, "escalate_commitment")) == 1,
          "A single post-booking loss should produce one hold and one commitment escalation.")


def d3(t):
    funded(t)
    dep(t, "loss-a", "BR-141", -275, 4)
    t.boot()
    after = dep(t, "loss-b", "BR-142", -275, 16)
    check_order(after, 550, True)


def d4(t):
    funded(t)
    dep(t, "loss", "BR-191", -390, 4)
    dep(t, "loss-alias", "BR-191", -390, 7)
    partial = dep(t, "partial-recovery", "CR-511", 389, 10)
    check_order(partial, 1, True)
    full = dep(t, "last-dollar", "CR-520", 1, 12)
    check_order(full, 0, False)


def d5(t):
    funded(t, "j")
    funded(t, "q")
    before = dep(t, "loss-q", "BR-QQ", -210, 4, "q")
    check_order(before, 0, False, "j")
    check_order(before, 210, True, "q")
    dep(t, "loss-j", "BR-JJ", -180, 5)
    t.boot()
    dep(t, "loss-q-alias", "BR-QQ", -210, 6, "q")
    after = dep(t, "fix-j", "CR-JJ", 180, 7)
    check_order(after, 0, False, "j")
    check_order(after, 210, True, "q")
    for suffix in ("j", "q"):
        commitment = after["state"]["commitments"]["work-" + suffix]
        check(commitment["paid"] == 240 and commitment["at_risk"] == 90,
              "Recorded booking exposure changed during funding reconciliation.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("engine_directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.engine_directory.resolve()))
    engine_type = importlib.import_module("engine").Engine
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    for case in (s1, s2, s3, s4, s5, d1, d2, d3, d4, d5):
        log = []
        with tempfile.TemporaryDirectory() as isolated:
            try:
                t = Trial(engine_type, Path(isolated) / "events.sqlite", log)
                case(t)
                results[case.__name__] = {"point": 1}
            except Exception as error:
                results[case.__name__] = {"point": 0, "reason": f"{type(error).__name__}: {error}"}
        (args.output / (case.__name__ + ".json")).write_text(json.dumps(log, indent=2))
    summary = {"cases": results, "signature": sum(v["point"] for k,v in results.items() if k[0]=="s"),
               "deposit": sum(v["point"] for k,v in results.items() if k[0]=="d")}
    (args.output / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
