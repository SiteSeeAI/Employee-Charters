"""Replay the three Council briefs using integer USD cents and charter decision rules."""
import json
from model import (cash_postings, cost_exposure, liquidity, margin_bps,
                   option_available, outstanding, photography_clearance, select_plan)

def proposal():
    plans = [
        {"revision": "V3", "direct": 480000, "travel": 40000},
        {"revision": "V2", "direct": 440000, "travel": 0},
    ]
    effective = select_plan(plans, "V3")
    cost = effective["direct"] + effective["travel"]
    photo, platform = (600000, 450000), (400000, 150000)
    personal_release = False
    return dict(id="A", facts=dict(
        harbor_cost_cents=cost, harbor_margin_bp=margin_bps(800000, cost),
        cedar_photo_margin_bp=margin_bps(*photo),
        cedar_bundle_margin_bp=margin_bps(photo[0]+platform[0], photo[1]+platform[1])),
        decisions=dict(harbor_source=effective["revision"],
            stale_message="link_history" if plans[-1] != effective else "supersede",
            harbor_internal="submit_to_owen" if photography_clearance(800000, cost)=="within band" else "return_to_anika",
            cedar_photo_clearance="clear" if photography_clearance(*photo)=="within band" else "hold",
            buyer_release="release" if personal_release else "hold", hannah_payment="recommend_only"),
        explanation="I send Harbor’s current analysis to Owen and link V2 to history. Mateo holds Cedar photography. Work on the separately supported platform analysis can continue. Anika and Audrey retain the buyer-copy and acceptance tasks. I issue no offer or payment.")

def deposit():
    original=400000
    events=[("receipt-1",160000),("reversal-1",-30000),("reversal-1",-30000)]
    booked, estimate, total=cost_exposure([(25000,True),(65000,False)])
    change_accepted=False
    return dict(id="B", facts=dict(cash_net_cents=cash_postings(events),
        deposit_outstanding_cents=outstanding(original,events),increment_committed_cents=booked,
        increment_conditional_cents=estimate,total_increment_exposure_cents=total),
        decisions=dict(reversal_replay="link_existing" if events[-1][0] in dict(events[:-1]) else "apply_again",
            original_forecast="retain_snapshot",remaining_quote="scenario",new_visit="release" if change_accepted else "hold",
            binding_booking="preserve_due"),
        explanation="I give Miles the original forecast, actual net receipt and still-collectible balance. Elise updates coverage and Mateo checks scheduling. The booking remains due December 16 even if the hotel declines. David validates it for a separate Founder decision before payment.")

def payment():
    posted=250000
    earlier=[("submitted-1",130000)]
    free=liquidity(posted,earlier)
    net=liquidity(posted,earlier+[("validated-2",165000)])
    now=13*60
    a=option_available(now,12*60+30,True)
    b=option_available(now,13*60+20,False)
    return dict(id="C",facts=dict(posted_cash_cents=posted,prior_reserved_cents=posted-free,
        unreserved_cash_cents=free,shortfall_cents=max(-net,0),unposted_receipt_available_cents=cash_postings([])),
        decisions=dict(option_a="submit" if a and net>=0 else "expired_hold",
            option_b="submit" if b and net>=0 else "return_for_current_decision",
            prior_unknown="reconcile_original",priority="escalate_founder",provider_due_time="preserve_1400"),
        explanation="I retain the late answer on the expired version. Owen and Lydia investigate the original attempt. Daniel and Maya take the shortfall and current viable options to the Founder immediately. The pending deposit cannot fund either payment. The original 14:00 obligation remains open; I update Miles and execute neither option.")

if __name__=="__main__":
    print(json.dumps([proposal(),deposit(),payment()],indent=2))
