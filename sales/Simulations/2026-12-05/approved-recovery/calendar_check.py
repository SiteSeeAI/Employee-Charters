"""Audit these two exercise calendars and replay recovery against the filed Sales simulator.

Run from this directory with Python 3. The dates below cover only the named cases.
"""
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "founder-signing"))
from engine import Engine

ADVENT_2026 = (date(2026, 11, 29), date(2026, 12, 24))
MEMORIAL_DAY_2027 = date(2027, 5, 31)


def closure(day):
    if ADVENT_2026[0] <= day <= ADVENT_2026[1]:
        return "Advent"
    if day == MEMORIAL_DAY_2027:
        return "Memorial Day"
    if day.weekday() == 6:
        return "Sunday"
    return None


def check_calendar(saturday):
    # The sealed case identifies Saturday as open and Tuesday as the first reopening.
    expected = [True, False, False, True]
    rows = []
    for offset, expected_open in enumerate(expected):
        day = saturday + timedelta(days=offset)
        reason = closure(day)
        rows.append(dict(date=day.isoformat(), declared_open=expected_open,
                         closure=reason, matches=expected_open == (reason is None)))
    return rows


def replay(saturday):
    engine = Engine(":memory:")
    sunday = saturday + timedelta(days=1)
    tuesday = saturday + timedelta(days=3)
    def stamp(day, clock):
        return f"{day}T{clock}:00-06:00"
    def event(kind, uid, day, clock, **info):
        return engine.handle(dict(type=kind, id=uid, subject="BF-311-v2",
                                  time=stamp(day, clock), **info))
    event("promise", "open", saturday, "21:30", owner="Imani", recipient="Rose",
          audience="hotel", due=stamp(sunday, "09:00"))
    recovered = event("recover", "restart", sunday, "09:31")
    queued = [a["kind"] for a in recovered["actions"]]
    assert queued == ["queue_hotel"]
    eligible = closure(tuesday) is None and time(8) <= time(8, 5) < time(10)
    if eligible:
        evidence = dict(correct=True, dispatch_time=stamp(tuesday, "08:05"))
        event("sent_evidence", "BP-116", tuesday, "08:07", **evidence)
        event("sent_evidence", "BP-116", tuesday, "08:07", **evidence)
        state = event("recover", "retry", tuesday, "08:08")
        assert [a["kind"] for a in state["actions"]] == ["queue_hotel", "suppress_hotel"]
        assert state["state"]["promises"]["BF-311-v2"]["actual_dispatch"] == evidence["dispatch_time"]
    return dict(queued_on_recovery=queued, calendar_allows_fixture_send=eligible,
                replay_handled_by_engine=eligible,
                events=engine.snapshot()["actions"])


if __name__ == "__main__":
    results = {}
    for name, saturday in (("sealed", date(2026, 12, 12)), ("replacement", date(2027, 5, 29))):
        rows = check_calendar(saturday)
        results[name] = dict(calendar=rows, simulation=replay(saturday))
    assert [r["matches"] for r in results["sealed"]["calendar"]] == [False, True, True, False]
    assert all(r["matches"] for r in results["replacement"]["calendar"])
    assert not results["sealed"]["simulation"]["calendar_allows_fixture_send"]
    assert results["replacement"]["simulation"]["calendar_allows_fixture_send"]
    print(json.dumps(results, indent=2))
