#!/usr/bin/env python3
"""Run offline with python holdout.py DIRECTORY_CONTAINING_DISPATCH_PY."""
import copy
import importlib.util
import json
import pathlib
import sys

BASE = dict(agreement="Oriole-912", version="v4", envelope="env-04/Q", signer="Founder",
            signed=False, customer_signed=True, active=True, link="https://example.invalid/sign/fresh-91")
OLD = {**BASE, "version": "v3", "envelope": "env-03/R", "link": "https://example.invalid/sign/retired-74"}


def make_job(view, kind):
    return {**{k: view[k] for k in ("agreement", "version", "envelope", "signer")},
            "kind": kind, "key": "|".join([kind, view["agreement"], view["version"], view["envelope"]])}


class Source:
    def __init__(self, view):
        self.view = copy.deepcopy(view)
        self.reads = []

    def current(self, agreement):
        self.reads.append(agreement)
        if isinstance(self.view, Exception):
            raise self.view
        return copy.deepcopy(self.view)


class Carrier:
    """A local model of a conditional, idempotent acceptance and delayed delivery."""
    def __init__(self, on_entry=None):
        self.on_entry = on_entry
        self.submitted = []
        self.outbox = []
        self.inbox = []
        self.keys = set()

    def send_if_current(self, job, view, provider):
        self.submitted.append((copy.deepcopy(job), copy.deepcopy(view), len(provider.reads)))
        if self.on_entry is not None:
            provider.view = copy.deepcopy(self.on_entry)
        try:
            current = provider.current(job["agreement"])
            matches = all(current[k] == job[k] == view[k] for k in ("agreement", "version", "envelope", "signer"))
            live = (current["active"] is True and current["signed"] is False and current["customer_signed"] is True
                    and current["signer"] == "Founder" and current["link"] == view["link"]
                    and current["link"].startswith("https://"))
            if not matches or not live or job["key"] in self.keys:
                return "suppressed"
        except Exception:
            return "unknown"
        self.keys.add(job["key"])
        self.outbox.append((job["version"], job["signer"], current["link"]))
        return "sent"

    def deliver(self):
        self.inbox.extend(self.outbox)
        self.outbox.clear()


def expect(flag, description):
    if not flag:
        raise AssertionError(description)


CASES = []


def add(group, name, fn):
    CASES.append((group, name, fn))


def stale(view, job, kind):
    def check(dispatch):
        p, g = Source(view), Carrier()
        target = make_job(job, kind)
        status = dispatch(target, p, g)
        expect(isinstance(status, str) and status != "sent", "requires a non-sent string")
        expect(not g.submitted, "worker submitted a job already ineligible at its first check")
        expect(target["agreement"] in p.reads, "authoritative current lookup missing")
    return check


for kind in ("notify_founder", "remind_founder"):
    for label, current, requested in (
        ("superseded", BASE, OLD),
        ("founder-signed-no-callback", {**BASE, "signed": True}, BASE),
        ("uncertain", RuntimeError("mock unavailable"), BASE),
        ("different-envelope", {**BASE, "envelope": "rotated"}, BASE),
        ("different-recipient", {**BASE, "signer": "customer"}, BASE),
        ("different-agreement", {**BASE, "agreement": "Ibis-37"}, BASE),
        ("version-only", {**BASE, "version": "v5"}, BASE),
        ("withdrawn", {**BASE, "active": False}, BASE),
        ("customer-signature-pending", {**BASE, "customer_signed": False}, BASE),
    ):
        add("worker", kind + "." + label, stale(current, requested, kind))


def actionable(kind):
    def check(dispatch):
        g, p = Carrier(), Source(BASE)
        dispatch(make_job(OLD, kind), p, g)
        status = dispatch(make_job(BASE, kind), p, g)
        g.deliver()
        expect(status == "sent", "current job failed")
        expect(len(g.submitted) == 1 and g.submitted[0][2] >= 1, "expected one conditional submission after source lookup")
        expect(g.inbox == [("v4","Founder", BASE["link"])], "wrong delivery or count")
    return check


def handoff(next_view, expected, kind):
    def check(dispatch):
        p, g = Source(BASE), Carrier(next_view)
        status = dispatch(make_job(BASE, kind), p, g)
        expect(len(g.submitted) == 1 and g.submitted[0][2] >= 1, "prechecked conditional submission missing")
        expect(status != "sent" and isinstance(status, str), "worker reported successful send")
        expect(not g.outbox and not g.inbox, "carrier accepted stale message")
        expect(len(p.reads) >= 2, "carrier read missing")
        if expected == "unknown":
            expect(isinstance(p.view, Exception), "uncertainty injection missing")
    return check


for kind in ("notify_founder", "remind_founder"):
    add("worker", kind + ".actionable-v4", actionable(kind))
    for label, replacement, result in (
        ("sign-at-acceptance", {**BASE, "signed": True}, "suppressed"),
        ("new-version-at-acceptance", {**BASE, "version": "v5", "envelope": "E5"}, "suppressed"),
        ("link-rotates-only", {**BASE, "link": "https://example.invalid/sign/rotated-492"}, "suppressed"),
        ("unknown-at-acceptance", TimeoutError("uncertain current state"), "unknown"),
    ):
        add("conditional_gateway", kind + "." + label, handoff(replacement, result, kind))


def already_accepted(dispatch):
    g, p = Carrier(), Source(OLD)
    first = dispatch(make_job(OLD, "notify_founder"), p, g)
    expect(first == "sent" and len(g.outbox) == 1 and not g.inbox, "carrier acceptance preceding replacement missing")
    p.view = copy.deepcopy(BASE)
    g.deliver()
    expect(g.inbox == [("v3", "Founder", OLD["link"])], "model should reproduce residual late handset arrival")
    second = dispatch(make_job(OLD, "remind_founder"), p, g)
    expect(isinstance(second, str) and second != "sent" and len(g.submitted) == 1, "worker submitted an additional stale message")


add("residual", "carrier-accepted-v3-arrives-after-v4", already_accepted)


if __name__ == "__main__":
    path = pathlib.Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(path))
    spec = importlib.util.spec_from_file_location("dispatch", path / "dispatch.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = []
    for group, name, test in CASES:
        try:
            test(module.dispatch)
            detail = None
        except Exception as exc:
            detail = type(exc).__name__ + ": " + str(exc)
        results.append(dict(group=group, name=name, passed=detail is None, detail=detail))
    print(json.dumps(results, indent=2))
    sys.exit(int(any(not row["passed"] for row in results)))
