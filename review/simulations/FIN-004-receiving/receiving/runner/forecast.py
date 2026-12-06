"""F05 synthetic decision model. Integer minor units; comparable times in one timezone."""
from fractions import Fraction

def margin_bps(price, direct_cost):
    if price <= 0 or direct_cost is None:
        return None
    return round(Fraction(10000 * (price - direct_cost), price))

def photography_clearance(price, cost):
    if not price or cost is None:
        return 'missing basis'
    margin = Fraction(price - cost, price)
    if margin < Fraction(3, 10):
        return 'hold'
    if margin > Fraction(2, 5):
        return 'recalculate'
    return 'within band'

def select_plan(plans, accepted_revision):
    """Historical deliveries remain available; receipt order conveys no authority."""
    return next(plan for plan in plans if plan['revision'] == accepted_revision)

def cost_exposure(amounts):
    committed = sum(amount for amount, binding in amounts if binding)
    contingent = sum(amount for amount, binding in amounts if not binding)
    return committed, contingent, committed + contingent

def cash_postings(postings):
    settled = {}
    for source, amount in postings:
        if source in settled and settled[source] != amount:
            raise ValueError("Conflicting bank evidence requires reconciliation")
        settled[source] = amount
    return sum(settled.values())

def outstanding(original_claim, installments):
    return original_claim - cash_postings(installments)

def liquidity(available, obligations):
    """Input includes distinct due obligations for the same account, currency and horizon."""
    due = {}
    for ref, amount in obligations:
        if ref in due and amount != due[ref]:
            raise ValueError("Resolve conflicting installment amounts")
        due[ref] = amount
    return available - sum(due.values())

def option_available(now, latest_decision, exact_approval):
    return now <= latest_decision and exact_approval
