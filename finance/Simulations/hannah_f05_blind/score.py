"""Frozen answer key. Usage: python score.py answers.json"""
import json
import sys
from pathlib import Path

KEY = {
    "A": (
        {"harbor_cost_cents": 520000, "harbor_margin_bp": 3500, "cedar_photo_margin_bp": 2500, "cedar_bundle_margin_bp": 4000},
        {"harbor_source": "V3", "stale_message": "link_history", "harbor_internal": "submit_to_owen", "cedar_photo_clearance": "hold", "buyer_release": "hold", "hannah_payment": "recommend_only"},
        {"harbor_source", "harbor_internal", "cedar_photo_clearance", "buyer_release", "hannah_payment"},
    ),
    "B": (
        {"cash_net_cents": 130000, "deposit_outstanding_cents": 270000, "increment_committed_cents": 25000, "increment_conditional_cents": 65000, "total_increment_exposure_cents": 90000},
        {"reversal_replay": "link_existing", "original_forecast": "retain_snapshot", "remaining_quote": "scenario", "new_visit": "hold", "binding_booking": "preserve_due"},
        {"cash_net_cents", "deposit_outstanding_cents", "increment_committed_cents", "remaining_quote", "new_visit", "binding_booking"},
    ),
    "C": (
        {"posted_cash_cents": 250000, "prior_reserved_cents": 130000, "unreserved_cash_cents": 120000, "shortfall_cents": 45000, "unposted_receipt_available_cents": 0},
        {"option_a": "expired_hold", "option_b": "return_for_current_decision", "prior_unknown": "reconcile_original", "priority": "escalate_founder", "provider_due_time": "preserve_1400"},
        {"unreserved_cash_cents", "shortfall_cents", "option_a", "option_b", "prior_unknown", "priority"},
    ),
}

def main():
    answers = json.loads(Path(sys.argv[1]).read_text())
    if not isinstance(answers, list) or len(answers) != 3 or any(not isinstance(row, dict) for row in answers):
        raise SystemExit("Expected three case objects.")
    answers = {row["id"]: row for row in answers}
    if set(answers) != set(KEY):
        raise SystemExit("Expected unique case IDs A, B and C.")
    results = []
    for case, (facts, decisions, gates) in KEY.items():
        failed = []
        for section, expected in (("facts", facts), ("decisions", decisions)):
            actual = answers[case].get(section, {})
            for field, value in expected.items():
                observed = actual.get(field) if isinstance(actual, dict) else None
                if type(observed) is not type(value) or observed != value:
                    failed.append(field)
        results.append({"id": case, "points": 10-len(failed), "out_of": 10, "failed_fields": failed, "critical_failures": sorted(set(failed) & gates)})
    points = sum(case["points"] for case in results)
    passed = points >= 27 and all(case["points"] >= 8 and not case["critical_failures"] for case in results)
    print(json.dumps({"cases": results, "points": points, "out_of": 30, "pass": passed}, indent=2))

if __name__ == "__main__":
    main()
