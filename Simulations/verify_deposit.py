"""Department-level regression on the current Finance receiving model."""
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "elise_f03"))
from model import Billing, Invoice, Order, PaymentLine, Posting


def verify():
    model = Billing()
    invoice = "group-104"
    group = {"Harbor House": 90000, "Cedar Court": 60000}
    deadline = datetime(2026, 12, 14, 16, tzinfo=timezone.utc)
    model.register(Invoice(invoice, "Group", 300000, 150000, group, deadline))
    for order in group:
        model.orders[order] = Order(invoice, accepted=True)
    payment = PaymentLine("card","group-receipt","Group",invoice,150000,1500)
    model.settle("posted-1",148500,[payment])

    def check(label, expected):
        receipt = model.coverage(invoice)
        model.receive_coverage(receipt)
        eligible = {o for o in group if model.orders[o].schedule == "eligible"}
        if model.funded(invoice) != expected or eligible != expected:
            raise AssertionError((label, eligible, expected))
        print(f"{label}: {', '.join(sorted(eligible)) or 'both held'}")

    check("Bank posting only", set())
    model.authorize("apply", payment.key, invoice, 150000)
    model.apply(payment.key, invoice, 150000)
    check("Applied to invoice, no Founder allocation to orders", set())
    try:
        model.allocate(invoice, group)
    except ValueError:
        pass
    else:
        raise AssertionError("Unapproved order allocation accepted")
    check("Unapproved allocation attempt", set())
    model.authorize("allocate", invoice, (("Harbor House",90000),))
    model.allocate(invoice, {"Harbor House":90000})
    check("Exact Founder allocation to Harbor only", {"Harbor House"})
    model.authorize("allocate", invoice, tuple(sorted(group.items())))
    model.allocate(invoice, group)
    check("Exact Founder allocation to Harbor and Cedar", set(group))
    model.reverse(Posting("bank","reverse-1",payment.key,40000,"Harbor House"))
    check("Group credit falls to $1,100 below the $1,500 deposit floor", set())


if __name__ == "__main__":
    verify()
