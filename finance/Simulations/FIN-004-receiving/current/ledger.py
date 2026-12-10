"""Isolated, deterministic, in-memory charter decision simulation. No live sends or money movement."""
import json
import sys
from decimal import Decimal
from datetime import datetime, timedelta


def money(value):
    return Decimal(str(value))


def instant(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.utcoffset() is not None else None


def verifier_authorized(grants, verifier, invoice, payer, at):
    """Read the separate synthetic access register at the instant of each check."""
    when = instant(at)
    if when is None or not isinstance(verifier, str) or not verifier:
        return False
    for grant in grants:
        if (grant.get("role") != "Finance collections verifier"
                or (grant.get("verifier"), grant.get("invoice"), grant.get("payer"))
                != (verifier, invoice, payer)):
            continue
        start = instant(grant.get("valid_from"))
        end = instant(grant.get("valid_until"))
        if start is None or when < start:
            continue
        if "valid_until" not in grant or (end is not None and when < end):
            return True
    return False


def simulate(events, collection_grants=()):
    invoices, receipts, notices, decisions, releases = {}, {}, {}, {}, {}
    claimed_initials = set()
    journal = []
    sends = 0

    def record(event, result, **data):
        journal.append({"at": event["at"], "event": event["type"], "result": result, **data})

    def balance(invoice):
        return invoices[invoice]["amount"] - sum(
            (row["amount"] for row in receipts.values() if row.get("applied") == invoice),
            Decimal(0),
        )

    def pending(invoice):
        payer = invoices[invoice]["payer"]
        return [ref for ref, row in receipts.items() if not row.get("applied")
                and row.get("payer") == payer
                and row.get("candidate") in (None, invoice)]

    def apply(ref, invoice):
        row = receipts[ref]
        if invoice not in invoices or row["payer"] != invoices[invoice]["payer"]:
            return False
        if row.get("applied"):
            return row["applied"] == invoice
        row["applied"] = invoice
        invoices[invoice]["version"] += 1
        return True

    for e in events:
        kind, invoice, payer = e["type"], e.get("invoice"), e.get("payer")
        if kind == "invoice":
            if invoice in invoices:
                raise ValueError("Repeated invoice registration")
            invoices[invoice] = {"payer": payer, "name": e.get("business_name", payer),
                                 "amount": money(e["amount"]), "version": 1, "disputed": Decimal(0),
                                 "due_at": e.get("due_at"), "deposit_floor": money(e.get("deposit_floor", 0)),
                                 "orders": {k: money(v) for k, v in e.get("orders", {}).items()}}
            record(e, "invoice_registered", payer=payer, invoice=invoice)
        elif kind == "receipt":
            ref = (e.get("source_account", "default"), e["ref"])
            previous = receipts.get(ref)
            verified = e.get("verified") is True
            if previous:
                if (previous["amount"], previous["payer"]) != (money(e["amount"]), payer):
                    record(e, "conflicting_reference_exception", ref=ref)
                    continue
                if previous["verified"] or not verified:
                    record(e, "duplicate_ignored", ref=ref)
                    continue
            if not verified:
                receipts[ref] = {"payer": payer, "amount": money(e["amount"]), "candidate": invoice or e.get("candidate_invoice"), "verified": False}
                record(e, "reported_pending_verification", ref=ref, payer=payer)
                continue
            receipts[ref] = {"payer": payer, "amount": money(e["amount"]), "candidate": invoice or e.get("candidate_invoice"), "verified": True}
            applied = e.get("approved") is True and apply(ref, invoice)
            record(e, "received_applied" if applied else "received_unapplied", payer=payer, ref=ref, amount=str(money(e["amount"])))
        elif kind == "allocate":
            ref = (e.get("source_account", "default"), e["ref"])
            applied = e.get("approved") is True and receipts.get(ref, {}).get("verified") and apply(ref, invoice)
            if applied:
                remaining = receipts[ref]["amount"]
                mapping = {k: money(v) for k, v in e.get("orders", {}).items()}
                if any(v < 0 or k not in invoices[invoice]["orders"] for k, v in mapping.items()) or sum(mapping.values()) > remaining:
                    raise ValueError("Invalid order allocation")
                if "orders" in e:
                    if ref in decisions and decisions[ref] != mapping:
                        invoices[invoice]["version"] += 1
                    decisions[ref] = mapping
            record(e, "applied" if applied else "allocation_held", ref=ref)
        elif kind == "release_order":
            inv = invoices[invoice]
            order = e["order"]
            applied = inv["amount"] - balance(invoice)
            covered = sum(m.get(order, 0) for ref, m in decisions.items() if receipts[ref].get("applied") == invoice)
            allowed = order in inv["orders"] and applied >= inv["deposit_floor"] and covered >= inv["orders"][order] and covered > 0
            current = e.get("version", inv["version"]) == inv["version"]
            allowed = allowed and current and e.get("fresh", True) is True and e.get("accepted_scope", True) is True
            # Legacy coverage inquiries return eligibility. Only a checked release creates an assignment.
            key = (invoice, order)
            if allowed and e.get("fresh") is True and e.get("accepted_scope") is True:
                if key not in releases:
                    releases[key] = {"assignment": f"schedule-{len(releases)+1}", "owner": "Aaron",
                                     "invoice": invoice, "order": order, "version": inv["version"], "at": e["at"]}
            claim = releases.get(key)
            record(e, "order_eligible" if allowed else "order_held", order=order, allocated=str(covered),
                   schedule_claim_count=int(claim is not None), assignment=claim)
        elif kind == "dispute":
            if not invoices[invoice]["disputed"] and money(e["amount"]) > 0:
                invoices[invoice]["original_dispute_at"] = e["at"]
            invoices[invoice]["disputed"] = money(e["amount"])
            invoices[invoice]["version"] += 1
            record(e, "dispute_recorded", invoice=invoice)
        elif kind == "prepare":
            notice = e["notice"]
            prev = notices.get(notice)
            if prev and (prev["claimed"] or prev["invoice"] != invoice or prev["payer"] != payer):
                record(e, "prior_attempt_requires_reconciliation", notice=notice)
                continue
            inv = invoices.get(invoice)
            if (not inv or inv["payer"] != payer
                    or e.get("business_name", inv["name"]) != inv["name"]):
                notices.pop(notice, None)
                record(e, "identity_mismatch", owner="Elise")
                continue
            if (e.get("sender") != "Anthony Mercer" or e.get("anthony_available") is not True
                    or e.get("prepared_check") is not True or e.get("verifier_grant") is not True
                    or type(e.get("action_version")) is not int
                    or e["action_version"] != inv["version"]
                    or not verifier_authorized(collection_grants, e.get("verifier"), invoice, payer, e["at"])):
                notices.pop(notice, None)
                record(e, "held_for_verification", notice=notice, next_owner="Helen")
                continue
            collectible = max(Decimal(0), balance(invoice) - inv["disputed"])
            notices[notice] = {"invoice": invoice, "payer": payer, "expected": collectible,
                               "version": inv["version"], "claimed": False, "terminal": None,
                               "verifier": e["verifier"], "prepared_at": e["at"]}
            record(e, "first_check", notice=notice, invoice=invoice, version=inv["version"],
                   verifier=e["verifier"], collectible=str(collectible))
        elif kind == "dispatch":
            notice = e["notice"]
            n = notices.get(notice)
            if not n:
                record(e, "missing_preparation", notice=notice)
                continue
            inv = invoices[n["invoice"]]
            if (invoice != n["invoice"] or payer != n["payer"]
                    or e.get("sender") != "Anthony Mercer" or e.get("anthony_available") is not True
                    or e.get("final_check") is not True or e.get("verifier_grant") is not True
                    or e.get("verifier") != n["verifier"] or type(e.get("action_version")) is not int
                    or e["action_version"] != inv["version"]
                    or not verifier_authorized(collection_grants, e.get("verifier"), invoice, payer, e["at"])
                    or instant(e["at"]) < instant(n["prepared_at"])):
                n["terminal"] = "held_for_verification"
                record(e, "held_for_verification", notice=notice, next_owner="Helen")
                continue
            collectible = max(Decimal(0), balance(invoice) - inv["disputed"])
            data = {"invoice": invoice, "version": inv["version"], "notice": notice,
                    "verifier": n["verifier"], "collectible": str(collectible)}
            if n["claimed"] or n["terminal"] or invoice in claimed_initials:
                record(e, "retry_suppressed", **data)
                continue
            if collectible == 0:
                result = "cancelled_no_collectible_balance"
            elif pending(invoice):
                result = "held_for_payment_review"
            elif collectible != n["expected"] or n["version"] != inv["version"]:
                result = "stale_notice_recalculate"
            elif (e.get("fresh") is not True or e.get("authority") is not True
                  or e.get("window_open") is not True or e.get("link_valid") is not True
                  or (inv["due_at"] and e["at"] <= inv["due_at"])
                  or e.get("payer") != n["payer"]):
                result = "held_for_verification"
            else:
                n["claimed"] = True
                claimed_initials.add(invoice)
                sends += 1
                result = "simulated_provider_submission"
            if result == "held_for_payment_review":
                review_at = datetime.fromisoformat(e["at"]) + timedelta(hours=1)
                data["next_update"] = review_at.isoformat()
            n["terminal"] = result
            record(e, result, **data, next_owner="Elise" if result == "held_for_payment_review" else "Anthony")
        elif kind == "provider_result":
            n = notices.get(e["notice"])
            record(e, "reconcile_provider_reference" if n and n["claimed"] else "no_prior_submission", notice=e["notice"])
        else:
            raise ValueError(f"Unknown event type {kind}")
    return {"journal": journal, "simulated_submissions": sends, "posted_receipt_count": sum(r["verified"] for r in receipts.values()),
            "invoice_balances": {k: str(balance(k)) for k in invoices}}


def run_specimen(specimen):
    if isinstance(specimen, list):
        return simulate(specimen)
    return simulate(specimen["events"], specimen["collection_grants"])


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as src:
        print(json.dumps(run_specimen(json.load(src)), indent=2))
