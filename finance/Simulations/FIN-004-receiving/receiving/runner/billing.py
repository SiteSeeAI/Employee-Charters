"""Local receiving simulation for Elise's charter and five proposed extensions.

Money is integer USD cents. The authorization fixture represents the exact
Founder decision already returned to Elise. All endpoints are in-memory.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Invoice:
    number: str
    payer: str
    total: int
    floor: int
    required: dict
    deadline: datetime
    revision: int = 1


@dataclass(frozen=True)
class PaymentLine:
    rail: str
    ref: str
    payer: str
    invoice: str
    gross: int
    fee: int

    @property
    def key(self):
        return self.rail, self.ref


@dataclass(frozen=True)
class Posting:
    account: str
    ref: str
    original: tuple
    amount: int
    order: str | None


@dataclass
class Order:
    invoice: str
    accepted: bool
    schedule: str = "held"
    commitments: list = field(default_factory=list)
    dispatched: bool = False


@dataclass(frozen=True)
class Milestone:
    contract: str
    milestone: str
    payer: str
    amount: int
    revision: int = 1

    @property
    def key(self):
        return self.contract, self.milestone

    @property
    def instruction(self):
        return (*self.key, self.payer, self.amount, self.revision)


@dataclass(frozen=True)
class Delivery:
    invoice: str
    revision: int
    payer: str
    amount: int
    link: str
    destination: str
    balance_revision: int


class Billing:
    def __init__(self):
        self.invoices, self.orders, self.lines, self.statements = {}, {}, {}, {}
        self.applied, self.reversals, self.allocations = {}, {}, {}
        self.unattributed, self.grants, self.bank_conflicts = set(), set(), set()
        self.revisions, self.disputes = defaultdict(int), defaultdict(int)
        self.bank_cash = self.company_fee = 0
        self.links, self.last_delivery = {}, {}
        self.outbox, self.delivery_tasks, self.notices, self.demands = [], [], [], []
        self.money_transfers = []  # No transfer executor is available to Elise.
        self.billing, self.fulfillment, self.current, self.issued = {}, {}, {}, {}
        self.final_milestones, self.field_evidence, self.recoveries = {}, {}, []
        self.slot_owner = None

    def register(self, invoice):
        if invoice.number in self.invoices and self.invoices[invoice.number] != invoice:
            raise ValueError("conflicting invoice")
        self.invoices[invoice.number] = invoice

    def authorize(self, *instruction):
        self.grants.add(instruction)

    def consume(self, *instruction):
        if instruction not in self.grants:
            raise ValueError("exact personal authorization required")
        self.grants.remove(instruction)

    def intake(self, milestone, *, signed, due, copy_complete=True):
        self.current[milestone.key] = milestone
        if not signed:
            self.billing[milestone.key] = "return signed source via Felix to Monica"
            self.fulfillment[milestone.key] = "hold dependent scope"
            return
        self.billing[milestone.key] = "ready for decision" if due else "track future"
        self.fulfillment[milestone.key] = "accepted" if copy_complete else "return copy to Felix"

    def issue(self, milestone):
        key = milestone.key
        if self.current.get(key) != milestone or self.billing.get(key) != "ready for decision":
            raise ValueError("current evidence of a due milestone required")
        previous = self.issued.get(key)
        if previous:
            if previous[0] != milestone.instruction:
                raise ValueError("reconcile prior issue and adjustment")
            return previous[1]
        self.consume("invoice", *milestone.instruction)
        number = "issued-" + str(len(self.issued) + 1)
        self.issued[key] = (milestone.instruction, number)
        return number

    def settle(self, bank_ref, net, lines):
        fingerprint = (net, tuple(sorted(lines, key=lambda row: row.key)))
        if bank_ref in self.statements:
            if self.statements[bank_ref] != fingerprint:
                raise ValueError("changed statement")
            return
        keys = [line.key for line in lines]
        if len(set(keys)) != len(keys) or any(k in self.lines for k in keys):
            raise ValueError("duplicate processor line across settlements")
        if any(line.gross <= 0 or not 0 <= line.fee <= line.gross for line in lines):
            raise ValueError("invalid payment line")
        if sum(line.gross - line.fee for line in lines) != net:
            raise ValueError("statement does not reconcile")
        self.statements[bank_ref] = fingerprint
        self.lines.update({line.key: line for line in lines})
        self.company_fee += sum(line.fee for line in lines)
        self.bank_cash += net

    def unapplied(self, key):
        original = self.lines[key].gross
        return original - self.applied.get(key, 0)

    def owner_of_surplus(self, key):
        return "Helen" if self.unapplied(key) > 0 else None

    def apply(self, key, invoice, amount):
        line = self.lines[key]
        if (line.payer, line.invoice) != (self.invoices[invoice].payer, invoice):
            raise ValueError("payer/invoice mismatch")
        if not 0 < amount <= min(self.principal(invoice), self.unapplied(key)):
            raise ValueError("exceeds open principal or available receipt")
        self.consume("apply", key, invoice, amount)
        self.applied[key] = self.applied.get(key, 0) + amount
        self.revisions[invoice] += 1

    def credit(self, invoice):
        gross = sum(v for k, v in self.applied.items() if self.lines[k].invoice == invoice)
        reversed_credit = sum(p.amount for p in self.reversals.values()
                              if self.lines[p.original].invoice == invoice)
        return gross - reversed_credit

    def principal(self, invoice):
        return self.invoices[invoice].total - self.credit(invoice)

    def allocate(self, invoice, amounts):
        required = self.invoices[invoice].required
        if (sum(amounts.values()) > self.credit(invoice) or
            any(k not in required or v < 0 for k, v in amounts.items())):
            raise ValueError("allocation outside identified order or available credit")
        self.consume("allocate", invoice, tuple(sorted(amounts.items())))
        self.allocations[invoice] = amounts.copy()
        self.revisions[invoice] += 1

    def reverse(self, posting):
        key = posting.account, posting.ref
        if key in self.reversals:
            if self.reversals[key] != posting:
                original_event = self.reversals[key]
                affected = {self.lines[original_event.original].invoice}
                if posting.original in self.lines:
                    affected.add(self.lines[posting.original].invoice)
                for invoice in affected - self.bank_conflicts:
                    self.bank_conflicts.add(invoice)
                    self.revisions[invoice] += 1
                    self.receive_coverage(self.coverage(invoice))
                    self.notices.append({"ref": key, "invoice": invoice,
                        "reason": "conflicting reversal; verify source before release",
                        "to": {"Samuel", "Helen", "Mateo", "Felix", "Anthony"}})
                raise ValueError("conflicting bank facts require Samuel")
            return
        invoice = self.lines[posting.original].invoice
        available = self.applied.get(posting.original, 0) - sum(
            p.amount for p in self.reversals.values() if p.original == posting.original)
        if not 0 < posting.amount <= available:
            raise ValueError("reversal requires investigation")
        self.reversals[key] = posting
        self.bank_cash -= posting.amount
        self.revisions[invoice] += 1
        amounts = self.allocations.get(invoice, {})
        if posting.order in amounts and amounts[posting.order] >= posting.amount:
            amounts[posting.order] -= posting.amount
        else:
            self.unattributed.add(invoice)
        self.notices.append({"ref": key, "invoice": invoice,
                             "to": {"Mateo","Helen","Felix","Anthony","Irene","Samuel","Hannah"}})

    def funded(self, invoice):
        inv = self.invoices[invoice]
        if invoice in self.bank_conflicts or invoice in self.unattributed or self.credit(invoice) < inv.floor:
            return set()
        alloc = self.allocations.get(invoice, {})
        return {order for order, amount in inv.required.items()
                if alloc.get(order,0) >= amount and self.orders[order].accepted}

    def coverage(self, invoice):
        return invoice, self.revisions[invoice], frozenset(self.funded(invoice))

    def receive_coverage(self, receipt):
        invoice, rev, funded = receipt
        if receipt != self.coverage(invoice):
            return "superseded"
        for order in self.invoices[invoice].required:
            self.orders[order].schedule = "eligible" if order in funded else "held"
        return "accepted"

    def dispatch(self, name):
        order = self.orders[name]
        if order.dispatched:
            return "obtain provider status"
        if name not in self.funded(order.invoice) or order.schedule != "eligible":
            return "hold"
        return "eligible subject to other Operations gates"

    def bill_due(self, invoice, due):
        return max(0, self.principal(invoice) - self.disputes[invoice]) if due else 0

    def dispute(self, invoice, amount):
        self.disputes[invoice] = amount
        self.revisions[invoice] += 1

    def queue_demand(self, invoice, due):
        return invoice, self.revisions[invoice], self.bill_due(invoice,due)

    def dispatch_demand(self, request):
        invoice, revision, amount = request
        if request in self.demands:
            return "reconcile original delivery"
        if not amount or revision != self.revisions[invoice] or amount != self.bill_due(invoice,True):
            return "superseded"
        self.demands.append(request)
        return "submitted"

    def track_final(self, milestone):
        self.final_milestones[milestone.contract] = milestone
        self.intake(milestone,signed=True,due=False)

    def complete(self, contract, *, all_field, all_assets, deliver=True):
        self.field_evidence[contract] = (all_field, all_assets)
        if deliver and all_field:
            self.intake(self.final_milestones[contract],signed=True,due=True)

    def vendor_clock(self, contract):
        return all(self.field_evidence[contract])

    def missing_due(self):
        return [m.key for contract,m in self.final_milestones.items()
                if self.field_evidence.get(contract,(False,False))[0] and m.key not in self.issued
                and self.billing.get(m.key) in (None, "track future")]

    def recover_missing(self):
        for key in self.missing_due():
            self.intake(self.final_milestones[key[0]],signed=True,due=True)
            self.recoveries.append(key)

    def slot_review(self, invoice, posted, observed):
        inv = self.invoices[invoice]
        timing = "unverified"
        if posted is not None:
            timing = "posted on time" if posted <= inv.deadline else "posted late"
        slot = "reassigned" if self.slot_owner not in (None,inv.payer) else "check availability"
        return {"timing":timing, "posted":posted, "observed":observed,
                "slot":slot, "owner":"Mateo", "deadline":inv.deadline}

    def valid_link(self, draft):
        inv = self.invoices[draft.invoice]
        if (draft.balance_revision != self.revisions[draft.invoice]
                or draft.revision != inv.revision
                or not 0 < draft.amount <= self.bill_due(draft.invoice, True)):
            return False
        return draft.payer == inv.payer and self.links.get(draft.link) == (
            inv.payer, draft.invoice, inv.revision, draft.amount)

    def send_bill(self, invoice, payer, amount, link):
        draft = Delivery(invoice,self.invoices[invoice].revision,payer,amount,link,"bill-to on file", self.revisions[invoice])
        if not self.valid_link(draft):
            return False
        if draft not in self.outbox:
            self.outbox.append(draft)
        return True

    def delivery_result(self, attempt, result):
        if attempt not in self.outbox:
            raise ValueError("unknown dispatch")
        if self.last_delivery.get(attempt) == result:
            return
        self.last_delivery[attempt] = result
        if result == "hard bounce":
            self.delivery_tasks.append((attempt,"Felix","verify bill-to"))
            self.notices.append({"invoice":attempt.invoice,"to":{"Anthony","Mateo","Felix"}})

    def redeliver(self, original, destination, *, verified):
        if self.last_delivery.get(original) != "hard bounce" or not verified:
            return False
        new = Delivery(original.invoice,original.revision,original.payer,original.amount,
                       original.link,destination,original.balance_revision)
        if not self.valid_link(new):
            return False
        if new not in self.outbox:
            self.outbox.append(new)
        return True
