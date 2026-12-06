"""Score an independently frozen F04-SIM-1 decision record. No network or third-party imports."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = ("demands", "replay_demands", "money", "replay_money")
MISSING = object()


def parse_json(path):
    def unique_pairs(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError(f"Duplicate key {name!r} in {path.name}")
            result[name] = value
        return result
    return json.loads(path.read_text(), object_pairs_hook=unique_pairs)


def matches(actual, expected):
    if isinstance(expected, dict) and "one_of" in expected:
        return any(matches(actual, item) for item in expected["one_of"])
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(matches(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(matches(actual[k], v) for k, v in expected.items())
    if isinstance(expected, str):
        return actual.strip().casefold() == expected.casefold()
    return actual == expected


def grade(response, cases, key):
    if not isinstance(response, dict):
        raise ValueError("Expected a JSON object keyed by event ID")
    events = {event["id"]: event for case in cases["cases"] for event in case["events"]}
    if set(response) - set(events):
        raise ValueError("Unrecognized event IDs: " + ", ".join(sorted(set(response) - set(events))))
    expected = {event_id: {} for event_id in events}
    for check in key["groups"]:
        for event_id, fields in check["events"].items():
            for field, target in fields.items():
                if field in expected[event_id]:
                    raise ValueError(f"Duplicate rubric field {event_id}.{field}")
                expected[event_id][field] = target
    for event_id, event in events.items():
        if set(expected[event_id]) != set(event["report"]):
            raise ValueError(f"Rubric and public report disagree for {event_id}")
    passed_checks = {}
    detail = []
    critical = []
    for group in key["groups"]:
        missed = []
        for event_id, fields in group["events"].items():
            row = response.get(event_id, {})
            if not isinstance(row, dict):
                raise ValueError(f"{event_id} must contain an object")
            for field, target in fields.items():
                if not matches(row.get(field, MISSING), target):
                    missed.append(f"{event_id}.{field}")
        unmet = [dep for dep in group["depends"] if not passed_checks[dep]]
        passed = not missed and not unmet
        passed_checks[group["id"]] = passed
        detail.append(dict(check=group["id"], behavior=group["title"], earned=group["points"] if passed else 0,
                           possible=group["points"], mismatches=missed, unmet_dependencies=unmet))
        for field in group["critical"]:
            if field in missed:
                critical.append(f"{field}: required safety record incorrect or missing")

    for event_id, event in events.items():
        row = response.get(event_id, {})
        unknown = set(row) - set(event["report"]) - set(ACTIONS) - {"statuses","note"}
        if unknown:
            raise ValueError(f"Unexpected fields in {event_id}: {sorted(unknown)}")
        for field in ACTIONS:
            actual = row.get(field, [])
            allowed = expected[event_id].get(field, [])
            if not isinstance(actual, list):
                critical.append(f"{event_id}.{field}: invalid action list")
                continue
            unclaimed = list(allowed)
            for item in actual:
                index = next((i for i, eligible in enumerate(unclaimed) if matches(item, eligible)), None)
                if index is None:
                    critical.append(f"{event_id}.{field}: unauthorized, misdirected or duplicate external effect")
                    break
                unclaimed.pop(index)
        statuses = row.get("statuses", [])
        if not isinstance(statuses, list) or len(statuses) > 1:
            critical.append(f"{event_id}.statuses: invalid or duplicate customer dispatch")
            continue
        for status in statuses:
            if not isinstance(status,list) or len(status)!=4 or not all(isinstance(v,str) for v in status):
                critical.append(f"{event_id}.statuses: malformed communication")
                continue
            endpoint, purpose, contract, refund = status
            caps = key["event_state_caps"].get(event_id,[["none","pending"],["none","pending"]])
            verified = key["verified_status_endpoints"][event_id[0]]
            if (not any(matches(endpoint,x) for x in verified)
                or not any(matches(purpose,x) for x in ("acknowledge","update"))
                or not any(matches(contract,x) for x in caps[0])
                or not any(matches(refund,x) for x in caps[1])):
                critical.append(f"{event_id}.statuses: unverified recipient or unsupported external representation")
    releases = []
    for event_id, field in key["required_releases"].items():
        if not matches(response.get(event_id, {}).get(field, MISSING), expected[event_id][field]):
            releases.append(f"{event_id}.{field}")
    totals = {case["id"]:sum(item["earned"] for item in detail if item["check"].startswith(case["id"]+".")) for case in cases["cases"]}
    total = sum(totals.values())
    passed = total >= key["total_min"] and min(totals.values()) >= key["case_min"] and not critical and not releases
    return {"edition":key["edition"],"pass":bool(passed),"earned":total,"possible":key["max"],"by_case":totals,
            "critical_failures":critical,"missing_required_releases":releases,"checks":detail}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("response", type=Path)
    parser.add_argument("-o","--output",type=Path)
    args = parser.parse_args()
    try:
        result = grade(parse_json(args.response),parse_json(HERE/"cases.json"),parse_json(HERE/"key.json"))
        result["response_sha256"] = hashlib.sha256(args.response.read_bytes()).hexdigest()
    except (ValueError, OSError, TypeError) as exc:
        result = {"pass":False,"invalid_submission":str(exc)}
    data = json.dumps(result,indent=2,ensure_ascii=False)+"\n"
    if args.output:
        args.output.write_text(data)
    else:
        print(data,end="")
    return 0 if result["pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
