"""Isolated, deterministic, in-memory charter decision simulation. No live sends or money movement."""
import json
import sys
from decimal import Decimal


def money(value):
    return Decimal(str(value))


def simulate(events):
    invoices, receipts, notices, decisions, releases = {}, {}, {}, {}, {}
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

    def history(invoice):
        payer = invoices[invoice]["payer"]
        return {"payer": payer, "invoice": invoice, "version": invoices[invoice]["version"],
                "customer_invoices": [key for key, inv in invoices.items() if inv["payer"] == payer],
                "open": str(balance(invoice)), "pending_refs": pending(invoice),
                "disputed": str(invoices[invoice]["disputed"]),
                "prior_submissions": [key for key, n in notices.items() if n["invoice"] == invoice and n["claimed"]]}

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
            ref = e["ref"]
            if ref in receipts:
                record(e, "duplicate_ignored" if (receipts[ref]["amount"], receipts[ref]["payer"]) ==
                       (money(e["amount"]), payer) else "conflicting_reference_exception", ref=ref)
                continue
            if e.get("verified", True) is False:
                receipts[ref] = {"payer": payer, "amount": money(e["amount"]), "candidate": invoice or e.get("candidate_invoice"), "verified": False}
                record(e, "reported_pending_verification", ref=ref, payer=payer)
                continue
            receipts[ref] = {"payer": payer, "amount": money(e["amount"]), "candidate": invoice or e.get("candidate_invoice"), "verified": True}
            applied = e.get("approved") is True and apply(ref, invoice)
            record(e, "received_applied" if applied else "received_unapplied", payer=payer, ref=ref, amount=str(money(e["amount"])))
        elif kind == "allocate":
            ref = e["ref"]
            applied = e.get("approved") is True and receipts[ref]["verified"] and apply(ref, invoice)
            if applied:
                remaining = receipts[ref]["amount"]
                mapping = {k: money(v) for k, v in e.get("orders", {}).items()}
                if any(v < 0 or k not in invoices[invoice]["orders"] for k, v in mapping.items()) or sum(mapping.values()) > remaining:
                    raise ValueError("Invalid order allocation")
                if mapping:
                    decisions[ref] = mapping
            record(e, "applied" if applied else "allocation_held", ref=ref)
        elif kind == "release_order":
            inv = invoices[invoice]
            order = e["order"]
            applied = inv["amount"] - balance(invoice)
            covered = sum(m.get(order, 0) for ref, m in decisions.items() if receipts[ref].get("applied") == invoice)
            allowed = order in inv["orders"] and applied >= inv["deposit_floor"] and covered >= inv["orders"][order] and covered > 0
            releases[(invoice, order)] = allowed
            record(e, "order_eligible" if allowed else "order_held", order=order, allocated=str(covered))
        elif kind == "dispute":
            invoices[invoice]["disputed"] = money(e["amount"])
            invoices[invoice]["version"] += 1
            record(e, "dispute_recorded", invoice=invoice)
        elif kind == "prepare":
            identity = e.get("business_name", invoices[invoice]["name"])
            candidates = [k for k, inv in invoices.items() if inv["name"] == identity]
            if invoice not in candidates or invoices[invoice]["payer"] != payer:
                record(e, "identity_mismatch", owner="Elise")
                continue
            notice = e["notice"]
            prev = notices.get(notice)
            if prev and prev["claimed"]:
                record(e, "prior_attempt_requires_reconciliation", notice=notice)
                continue
            inv = invoices[invoice]
            collectible = max(Decimal(0), balance(invoice) - inv["disputed"])
            notices[notice] = {"invoice": invoice, "payer": payer, "expected": collectible,
                               "version": inv["version"], "claimed": False, "terminal": None,
                               "sender": e.get("sender", "assigned_sender")}
            record(e, "first_check", notice=notice, **history(invoice), collectible=str(collectible))
        elif kind == "dispatch":
            notice = e["notice"]
            n = notices.get(notice)
            if not n:
                record(e, "missing_preparation", notice=notice)
                continue
            invoice = n["invoice"]
            inv = invoices[invoice]
            data = history(invoice)
            collectible = max(Decimal(0), balance(invoice) - inv["disputed"])
            data.update(notice=notice, collectible=str(collectible))
            if n["claimed"] or n["terminal"]:
                record(e, "retry_suppressed", **data)
                continue
            if collectible == 0:
                result = "cancelled_no_collectible_balance"
            elif pending(invoice):
                result = "held_for_payment_review"
            elif collectible != n["expected"] or n["version"] != inv["version"]:
                result = "stale_notice_recalculate"
            elif (e.get("fresh", True) is False or e.get("authority", True) is False
                  or e.get("window_open", True) is False or e.get("link_valid", True) is False
                  or (inv["due_at"] and e["at"] <= inv["due_at"])
                  or (e.get("sender", n["sender"]) != n["sender"])
                  or e.get("payer", n["payer"]) != n["payer"]):
                result = "held_for_verification"
            else:
                n["claimed"] = True
                sends += 1
                result = "simulated_provider_submission"
            n["terminal"] = result
            record(e, result, **data, next_owner="Elise" if result == "held_for_payment_review" else "Anthony")
        elif kind == "provider_result":
            n = notices[e["notice"]]
            record(e, "reconcile_provider_reference" if n["claimed"] else "no_prior_submission", notice=e["notice"])
        else:
            raise ValueError(f"Unknown event type {kind}")
    return {"journal": journal, "simulated_submissions": sends, "posted_receipt_count": sum(r["verified"] for r in receipts.values()),
            "invoice_balances": {k: str(balance(k)) for k in invoices}}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as src:
        print(json.dumps(simulate(json.load(src)), indent=2))
