#!/usr/bin/env python3
"""Deterministic Finance operations simulator. All amounts are integer minor units."""
import argparse
import copy
import hashlib
import json
import re
import sqlite3
from decimal import Decimal
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CENTRAL = ZoneInfo("America/Chicago")
IRENE = "Irene Castillo"


def instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Timestamp requires a UTC offset")
    return result


def after(value, hours):
    return (instant(value).astimezone(timezone.utc) + timedelta(hours=hours)).isoformat()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def money(value):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("Expected nonnegative integer minor units")
    return value


def person(value):
    return str(value or "").strip().casefold()


def initialize(data):
    state = dict(run_id=data["run_id"], revision=0, receipts={}, transactions={}, reversals={},
                 decisions={}, observations={}, evidence={}, journal=[], tasks={}, dispatches=[],
                 cutoffs=[], reads={}, holds={}, obligations={}, actions={}, outbox=[], exceptions=[],
                 holidays=data.get("holidays", []))
    for raw in data.get("obligations", []):
        o = dict(raw)
        key = o["id"]
        if key in state["obligations"]:
            raise ValueError("Duplicate obligation")
        o.setdefault("invoice_id", key)
        o.setdefault("order_id", key)
        o.setdefault("currency", "USD")
        o["total_cents"] = money(o["total_cents"])
        o["posted_cents"] = money(o.get("posted_cents", 0))
        o["credits_cents"] = money(o.get("credits_cents", 0))
        o["covered_cents"] = money(o.get("covered_cents", o["posted_cents"]))
        o["revision"] = 0
        state["obligations"][key] = o
    return state


def outstanding(o):
    return max(0, o["total_cents"] - o["posted_cents"] - o["credits_cents"])


class Ledger:
    def __init__(self, state, event):
        self.s = state
        self.e = event
        self.balances_before=copy.deepcopy(state.get("trial_balance",{}))
        self.obligations_before=copy.deepcopy(state["obligations"])
        self.result = {"status": "processed", "reason": "", "task_ids": [], "journal_ids": []}

    def outcome(self, status, reason):
        self.result.update(status=status, reason=reason)

    def task(self, key, recipient, kind, payload, sender=IRENE):
        tasks = self.s["tasks"]
        if key not in tasks:
            task = dict(task_id=key, task_type=kind, sender=sender, recipient=recipient,
                        version=1, created_at=self.e["at"], due_at=after(self.e["at"], 12),
                        status="open", payload=copy.deepcopy(payload), history=[])
            tasks[key] = task
            self.s["outbox"].append(copy.deepcopy(task))
        self.result["task_ids"].append(key)
        return tasks[key]

    def hold(self, key, scope, reason):
        self.s["holds"][key] = dict(id=key, scope=scope, reason=reason, status="open",
                                   opened_by=self.e["id"], at=self.e["at"])

    def record_evidence(self):
        e = self.e
        key = e.get("evidence_id")
        if key:
            self.s["evidence"].setdefault(key, {"evidence_id": key, "observations":[]})["observations"].append(
                {"event_id":e["id"], "at":e["at"], "type":e["type"],
                 "receipt_id":e.get("receipt_id"), "transaction_id":e.get("transaction_id")})

    def journal(self, category, key, amount, details):
        rid=details.get("receipt_id",key)
        receipt=self.s["receipts"].get(rid,{})
        direction=receipt.get("direction","inflow")
        pairs={
          "confirmed provider payment":("provider advances","outbound payment clearing"),
          "gross receipt":("inbound payment clearing","unapplied customer receipts"),
          "processor fee":("company processor fee expense","inbound payment clearing"),
          "processor fee adjustment":("company processor fee expense","inbound payment clearing"),
          "bank settlement":("outbound payment clearing","bank cash") if direction=="outflow" else ("bank cash","inbound payment clearing"),
          "application":("unapplied customer receipts","customer receivables"),
          "reversal":("bank cash","provider advances") if direction=="outflow" else
                     (details.get("debit_account","customer receivables" if details.get("allocations") else "unapplied customer receipts"),"bank cash")
        }
        debit,credit=pairs[category]
        if category=="processor fee adjustment" and amount<0:
            debit,credit=credit,debit
        value=abs(amount)
        legs=[{"account":debit,"debit_cents":value,"credit_cents":0},
              {"account":credit,"debit_cents":0,"credit_cents":value}]
        balances=self.s.setdefault("trial_balance",{})
        currency=receipt.get("currency",self.e.get("currency","USD"))
        bal=balances.setdefault(currency,{})
        for line in legs:
            account=line["account"]
            bal[account]=bal.get(account,0)+line["debit_cents"]-line["credit_cents"]
        if sum(bal.values())!=0:
            raise ValueError("Unbalanced journal")
        entry = dict(id="J-%05d" % (len(self.s["journal"])+1), event_id=self.e["id"], at=self.e["at"],
                     kind=category, reference=key, amount_cents=amount, details=copy.deepcopy(details), legs=legs,
                     currency=currency, posted_by=IRENE, source_reference=self.e.get("transaction_id"),
                     original_entry_ids=[j["id"] for j in self.s["journal"] if j["reference"]==rid],
                     policies=["FIN-002 v0.00","FIN-004 v0.01"])
        self.s["journal"].append(entry)
        self.result["journal_ids"].append(entry["id"])
        return entry["id"]

    def work(self):
        self.record_evidence()
        method = getattr(self, "on_" + self.e["type"], None)
        if not method:
            self.outcome("returned", "Unsupported input event")
            return
        method()

    def identities(self, r):
        return dict(receipt_id=r["receipt_id"], transaction_id=r["transaction_id"], payer_id=r["payer_id"],
                    gross_cents=r["gross_cents"], fee_cents=r["fee_cents"], currency=r["currency"],
                    account_id=r.get("account_id"), source=r.get("source"),
                    evidence_ids=list(r["evidence_ids"]), bank_reference=r.get("bank_reference"),
                    bank_status=r["bank_status"], net_cents=r.get("net_cents"),
                    unapplied_cents=r["unapplied_cents"], direction=r["direction"])

    def targets(self, r):
        keys = set(r["candidate_ids"])
        for key, o in self.s["obligations"].items():
            if r.get("invoice_id") and o["invoice_id"] == r["invoice_id"]:
                keys.add(key)
        return sorted(k for k in keys if k in self.s["obligations"])

    def feed_gaps(self, o):
        accounts={r.get("account_id") for r in self.s["receipts"].values() if o.get("id") in self.targets(r)}
        if o.get("account_id"):
            accounts.add(o["account_id"])
        return [f for f in self.s.get("feeds", {}).values()
                if f["status"] not in ("fresh","current","ok","healthy","available","success","restored") and
                (not f.get("obligation_id") or f["obligation_id"] == o["id"]) and
                (not f.get("payer_id") or f["payer_id"] == o["payer_id"]) and
                (not f.get("account_id") or f["account_id"] in accounts or f.get("obligation_id")==o.get("id") and o.get("id"))]

    def obligation_view(self, o):
        group = [x for x in self.s["obligations"].values() if x["invoice_id"] == o["invoice_id"]]
        floor = o.get("invoice_floor_cents", (sum(x["total_cents"] for x in group)+1)//2)
        gate = o.get("gate_cents", (o["total_cents"]+1)//2)
        historical_coverage=sum(x["covered_cents"] for x in group)
        unattributed=sum(v.get("pending_attribution_cents",0) for v in self.s["reversals"].values() if v.get("invoice_id")==o["invoice_id"])
        coverage=max(0,historical_coverage-unattributed)
        invoice_open=sum(outstanding(x) for x in group)+unattributed
        ambiguous = [r["receipt_id"] for r in self.s["receipts"].values() if
                     r["direction"] == "inflow" and o["id"] in self.targets(r) and
                     r["payer_id"] == o["payer_id"] and r["unapplied_cents"] > 0 and
                     not (outstanding(o) == 0 and o["id"] in r["allocations"])]
        bank_gate = all(r["bank_status"] == "settled" for r in self.s["receipts"].values()
                        if any(k in r["allocations"] and r["allocations"][k] for k in [o["id"]]))
        gaps = self.feed_gaps(o)
        issues = [v["reason"] for v in self.s["holds"].values() if v["status"] == "open" and o["id"] in v["scope"]]
        disputed = o.get("disputed_cents", 0)
        balance = max(0, outstanding(o)-disputed)
        return dict(obligation_id=o["id"], invoice_id=o["invoice_id"], order_id=o["order_id"], payer_id=o["payer_id"],
                    invoice_version=o.get("invoice_version",o.get("version",1)), legal_payer=o["payer_id"],
                    total_cents=o["total_cents"], gross_applied_cents=o["posted_cents"], credits_cents=o["credits_cents"],
                    open_cents=outstanding(o), collectible_cents=balance, due_at=o.get("due_at"),
                    contact=o.get("authorized_sender", o.get("sender")), installment=o.get("installment",o.get("installment_kind")),
                    approved_coverage_cents=o["covered_cents"],current_property_coverage_cents=None if unattributed else o["covered_cents"],
                    current_property_coverage_verified=not bool(unattributed),gate_cents=gate,order_gap_cents=max(0,gate-o["covered_cents"]),
                    invoice_coverage_cents=coverage,invoice_outstanding_cents=invoice_open,unattributed_reversal_cents=unattributed,
                    historical_approved_coverage_cents=o["covered_cents"],allocation_status="property match pending" if unattributed else "attributed",
                    attribution_owner="Elise" if unattributed else None,
                    invoice_floor_cents=floor, invoice_floor_met=coverage>=floor,
                    common_floor_gap_cents=max(0,floor-coverage), bank_gate_met=bank_gate,
                    funding_status="eligible" if coverage>=floor and o["covered_cents"]>=gate and bank_gate and not issues and not gaps else "held",
                    collection_status="hold" if ambiguous or gaps or issues or disputed else ("cancel" if balance==0 else "review_due_terms"),
                    matching_owner="Elise" if ambiguous or issues else None, pending_receipts=ambiguous,
                    holds=issues, feed_gaps=gaps, revision=o["revision"])

    def notify(self, r, keys, kind):
        base = self.identities(r)
        base["effect"] = kind
        base["source_version"] = self.e["id"]
        base["actual_payer_id"]=r["payer_id"]
        base["entries"] = list(self.result["journal_ids"])
        base["reporting_period"] = str(instant(self.e["at"]).astimezone(CENTRAL).date())
        base["allocations"] = copy.deepcopy(r["allocations"])
        base["decision_id"] = r.get("decision_id")
        base["invoice_id"] = r["invoice_id"]
        base["obligation_ids"] = list(keys)
        base["installment_ids"] = list(r.get("provider_obligations",[]))
        base["policies"]=["FIN-002 v0.00","FIN-004 v0.01"]
        base["paired_ledger_reads"]=[self.result.get(k) for k in ("intake_read","conditional_read")]
        base["original_entry_ids"]=[j["id"] for j in self.s["journal"] if j["reference"]==r["receipt_id"]]
        base["bank_account_id"]=r.get("bank_account_id")
        base["receipt_observations"]=[v["id"] for v in self.s["observations"].values() if v.get("receipt_id")==r["receipt_id"]
                                      and v.get("evidence_id") in r["evidence_ids"] and v["id"] not in self.s.get("quarantined_observations",{})]
        base["all_source_keys"]={j["id"]:j["source_reference"] for j in self.s["journal"] if j["reference"]==r["receipt_id"]}
        effect_sign=-1 if r["direction"]=="outflow" else 1
        bank_change=0
        if kind=="settled":
            bank_change=effect_sign*(r.get("net_cents") or 0)
        elif kind=="reversal":
            bank_change=-effect_sign*self.e["amount_cents"]
        base.update(signed_bank_effect_cents=bank_change,original_bank_amount_cents=r.get("net_cents"),
                    original_transaction_id=r["transaction_id"],source_event_reference=self.e.get("transaction_id"),
                    source_event_amount_cents=self.e.get("amount_cents",self.e.get("gross_cents")),
                    source_event_evidence_id=self.e.get("evidence_id"),effective_at=self.e.get("effective_at",self.e["at"]),
                    discovered_at=self.e.get("discovered_at",self.e["at"]),observed_at=self.e.get("observed_at",self.e["at"]))
        if self.e.get("evidence_id") and self.e["evidence_id"] not in base["evidence_ids"]:
            base["evidence_ids"].append(self.e["evidence_id"])
        other_payer=[i for i in keys if self.s["obligations"][i]["payer_id"]!=r["payer_id"]]
        if other_payer and r["direction"]=="inflow":
            self.task("mismatch/"+self.e["id"],"Elise","Wrong payer: investigate unapplied cash",
                      dict(base,failed_obligations=other_payer,actual_payer_id=r["payer_id"],
                           registered_payers={i:self.s["obligations"][i]["payer_id"] for i in other_payer},reason="Source payer differs from registered legal payer",
                           next_owner="Elise",next_update=after(self.e["at"],1)))
        self.task("Samuel/"+self.e["id"], "Samuel", "Ledger entry", base)
        if r["direction"] == "outflow":
            if kind=="reversal":
                base.update(fieldwork_status="held",advance_status="returned",replacement_authorized=False,
                            reversal_reference=self.e["transaction_id"],next_owner="Owen",next_update=after(self.e["at"],1),
                            instructions="Hold dependent fieldwork; reconcile existing commitments. Replacement requires a fresh personal Founder decision and Owen’s separate assignment to Lydia.")
                self.task("Owen/"+self.e["id"],"Owen","Returned provider advance",base)
                for key in keys:
                    o=self.s["obligations"][key]
                    self.task("Mateo/"+key+"/"+self.e["id"],"Mateo","Provider advance returned; hold dependent fieldwork",
                              dict(base,obligation_id=key,installment_id=o.get("installment_id",key),order_id=o["order_id"],
                                   assignment_id=o.get("assignment_id"),next_owner="Mateo"),sender="Owen")
            else:
                self.task("Owen/"+self.e["id"], "Owen", "Provider installment evidence", base)
            return
        for key in keys:
            if key in other_payer:
                continue
            o = self.s["obligations"][key]
            o["revision"] += 1
            data = dict(base, **self.obligation_view(o))
            data["next_update"] = after(self.e["at"], 1)
            if data["unattributed_reversal_cents"]:
                data.update(collection_action="suppress stale notices; obtain fresh verified due amount",
                            fieldwork_status="hold preventable work on dependent orders",owner="Elise")
            self.task("Elise/"+key+"/"+self.e["id"], "Elise", "Receipt matching", data)
            for recipient, title in (("Anthony","Collectible balance"), ("Mateo","Deposit confirmation")):
                t = self.task(recipient+"/"+key+"/"+self.e["id"], recipient, title, data, sender="Elise")
                for old in self.s["tasks"].values():
                    if (old["recipient"]==recipient and old["task_id"]!=t["task_id"] and
                        old["payload"].get("obligation_id")==key and old["status"] in ("open","pending","returned")):
                        old["superseded_by"] = t["task_id"]
            if kind == "reversal":
                for recipient in ("Helen","Felix"):
                    self.task(recipient+"/"+key+"/"+self.e["id"], recipient, "Reversal exposure", data, sender="Elise")
        if kind == "reversal":
            self.task("Daniel/"+self.e["id"],"Daniel","Immediate financial exposure",base,sender="Helen")

    def source_key(self, e):
        return "|".join(str(e.get(k,"")) for k in ("source","account_id","transaction_id"))

    def direction(self, e):
        return "outflow" if person(e.get("direction")) in ("outflow","out","debit","outbound","payment_out","outgoing") else "inflow"

    def rows(self, e):
        return e.get("applications") or e.get("allocations") or ([{"obligation_id":e["obligation_id"],
                      "amount_cents":e.get("amount_cents", e.get("gross_cents",0))}] if e.get("obligation_id") else [])

    def repeat(self, r):
        e=self.e
        eid=e.get("evidence_id")
        keys={row["obligation_id"] for row in self.rows(e) if row.get("obligation_id")}
        observed={k:e.get(k) for k in ("payer_id","currency","gross_cents","invoice_id","fee_cents")}
        observed["direction"]=self.direction(e)
        observed["transaction_id"]=e.get("transaction_id")
        expected={k:r.get(k) for k in observed}
        if e["type"]=="bank_settled":
            expected["transaction_id"]=r.get("bank_reference") or r["transaction_id"]
        differences={k:{"expected":expected[k],"observed":v} for k,v in observed.items()
                     if v is not None and expected[k] is not None and v!=expected[k]}
        if keys and keys!=set(r["candidate_ids"]):
            differences["obligations"]={"expected":r["candidate_ids"],"observed":sorted(keys)}
        if differences or not e.get("verified",True):
            conflict=dict(event_id=e["id"],evidence_id=eid,receipt_id=r["receipt_id"],differences=differences,
                          source_reference=e.get("transaction_id"),owner="Samuel",next_update=after(e["at"],1))
            self.s.setdefault("quarantined_observations",{})[e["id"]]=conflict
            payload=dict(self.identities(r),conflict=conflict,proposed_obligations=sorted(keys),
                         original_obligations=r["candidate_ids"],reason="Conflicting source details require independent verification")
            self.task("Helen/"+e["id"],"Helen","Source reference conflict",payload)
            self.task("Samuel/collision/"+e["id"],"Samuel","Inspect conflicting movement reference",payload)
            fields=", ".join(sorted(differences)) or "verification status"
            self.outcome("returned","Conflicting source reference: "+fields)
            return
        if eid and eid not in r["evidence_ids"]:
            r["evidence_ids"].append(eid)
        self.outcome("linked","Existing movement retained; zero incremental effect")

    def intake(self, settled=False):
        e = self.e
        s = self.s
        rid = e.get("receipt_id") or e["transaction_id"]
        source_key = self.source_key(e)
        known = s["transactions"].get(source_key)
        r = s["receipts"].get(known or rid)
        if r:
            if not settled or (r["bank_status"] == "settled" and r.get("bank_reference") == e.get("transaction_id")):
                self.repeat(r)
                return None
            if r["bank_status"] == "settled":
                self.outcome("returned","Different bank reference for already-settled receipt requires independent matching")
                self.task("Samuel/"+e["id"],"Samuel","Settlement discrepancy",dict(self.identities(r), observed=e))
                return None
            return r
        status = person(e.get("status", e.get("processor_status","confirmed")))
        verified = e.get("verified", True) and status not in ("pending","unknown","submitted","authorized","unverified","failed","timeout")
        reported = person(e.get("source")) in ("remittance","remittance_advice","screenshot","email","customer")
        direction = self.direction(e)
        if not verified or reported or not e.get("transaction_id") or not e.get("evidence_id"):
            scope = [row["obligation_id"] for row in self.rows(e) if row.get("obligation_id")]
            self.hold("unverified/"+rid,scope,"Unverified payment evidence")
            owner="Owen" if direction=="outflow" else "Elise"
            self.task(owner+"/"+e["id"], owner,"Verify source and identify affected obligations",
                      dict(receipt_id=rid,obligations=scope,owner=owner,next_owner=owner,original_reference=e.get("transaction_id"), next_update=after(e["at"],1), evidence=e.get("evidence_id")))
            self.outcome("pending","Source result unresolved; no supported movement")
            return None
        old_hold=s["holds"].get("unverified/"+rid)
        if old_hold:
            old_hold.update(status="closed",resolved_by=e["id"],resolved_at=e["at"])
        gross = money(e["gross_cents"])
        fee = money(e.get("fee_cents",0))
        direction = self.direction(e)
        rows = self.rows(e)
        keys = [row["obligation_id"] for row in rows if row.get("obligation_id")]
        r = dict(receipt_id=rid,transaction_id=e["transaction_id"],payer_id=e.get("payer_id",e.get("counterparty_id")),
                 account_id=e.get("account_id"),source=e.get("source"),invoice_id=e.get("invoice_id"),currency=e.get("currency","USD"),
                 fee_cents=fee,gross_cents=gross,unapplied_cents=gross if direction=="inflow" else 0,allocations={},
                 reversed_cents=0,candidate_ids=keys,bank_status="awaiting settlement",net_cents=None,
                 direction=direction,evidence_ids=[e["evidence_id"]],identity_verified=e.get("identity_verified",True),
                 fee_bearer=e.get("fee_bearer","company"),at=e["at"])
        s["receipts"][rid] = r
        s["transactions"][source_key] = rid
        self.journal("gross receipt" if direction=="inflow" else "confirmed provider payment",rid,gross, self.identities(r))
        if fee:
            self.journal("processor fee",rid,fee,{"fee_bearer":r["fee_bearer"],"customer_demand_cents":0})
        if direction=="outflow":
            r["provider_obligations"] = list(keys)
            r["decision_id"] = e.get("decision_id")
            for row in rows:
                o = s["obligations"].get(row["obligation_id"])
                amount = row["amount_cents"]
                if o and len(rows)==1 and amount==gross and outstanding(o)>=amount and o["payer_id"]==r["payer_id"] and (
                   not o.get("decision_id") or o["decision_id"]==e.get("decision_id")) and o["currency"]==r["currency"] and o["invoice_id"]==r["invoice_id"]:
                    o["posted_cents"] += amount
                    o["revision"] += 1
                    r["allocations"][o["id"]] = amount
        if not settled:
            self.notify(r, self.targets(r), "confirmed")
        return r

    def on_payment_confirmed(self):
        self.intake()

    def on_bank_settled(self):
        e = self.e
        r = self.intake(settled=True)
        if not r:
            return
        gross = money(e.get("gross_cents",r["gross_cents"]))
        fee = money(e.get("fee_cents",r["fee_cents"]))
        net = money(e.get("net_cents",gross-fee))
        if (gross != r["gross_cents"] or gross-fee != net or e.get("currency",r["currency"])!=r["currency"] or
            (e.get("payer_id") and e["payer_id"] != r["payer_id"]) or not e.get("verified",True)):
            self.task("Samuel/"+e["id"],"Samuel","Settlement difference",
                      dict(self.identities(r),reported_gross_cents=gross,reported_net_cents=net,reported_fee_cents=fee))
            self.outcome("returned","Gross, fee, currency, payer or bank evidence differs")
            return
        if r["fee_cents"] != fee:
            self.journal("processor fee adjustment",r["receipt_id"],fee-r["fee_cents"],{"fee_bearer":r["fee_bearer"]})
            r["fee_cents"] = fee
        ref = e["transaction_id"]
        r.update(bank_status="settled",bank_reference=ref,bank_account_id=e.get("account_id"),net_cents=net)
        if e.get("evidence_id") and e["evidence_id"] not in r["evidence_ids"]:
            r["evidence_ids"].append(e["evidence_id"])
        self.s["transactions"][self.source_key(e)] = r["receipt_id"]
        self.journal("bank settlement",r["receipt_id"],net,dict(bank_reference=ref,
                     bank_account_id=r.get("bank_account_id"),customer_credit_increment_cents=0))
        self.notify(r, self.targets(r), "settled")
        self.subsequent("settlement",r)

    def on_decision_step(self):
        e = self.e
        case = self.s["decisions"].setdefault(e["case_id"], {"case_id":e["case_id"],"steps":[],"status":"recommendation pending"})
        action,actor,recipient=person(e["action"]),person(e["actor"]),person(e["recipient"])
        aliases={"recommend":"recommend","receipt":"receipt","return_disposition":"receipt",
                 "assign":"assign","assignment":"assign","accept_assignment":"accept_assignment","accept":"accept_assignment"}
        route=aliases.get(action)
        routes={"recommend":{("elise","helen"),("irene","helen"),("helen","daniel"),("daniel","maya"),("maya","operating founder")},
                "receipt":{("operating founder","maya"),("maya","daniel"),("daniel","helen"),("helen","elise")},
                "assign":{("helen","irene")},"accept_assignment":{("irene","helen")}}
        if not route or (actor,recipient) not in routes[route] or not e.get("evidence_id"):
            self.outcome("returned","Verified evidence and the authorized sender, recipient and action are required")
            return
        steps=case["steps"]
        if route=="recommend":
            if not e.get("version") or not e.get("receipt_id") or not e.get("invoice_id") or not e.get("allocations"):
                self.outcome("returned","Exact version, invoice, receipt and amounts required")
                return
            current=case.get("source_case",{})
            prior_version=current.get("version",e["version"])
            if (e["version"]<prior_version or
                e["version"]==prior_version and current and not self.same_scope(e,current)):
                self.outcome("returned","Proposal version or scope differs")
                return
            if e["version"]>prior_version:
                case.pop("authorized_event",None)
                case.pop("decision_id",None)
                case.pop("assignment",None)
                case["status"]="recommendation pending"
            if actor not in ("elise","irene") and not any(x["action"]=="recommend" and x["recipient"]==actor and
                   x["version"]==e["version"] for x in steps) and not e.get("pending_reviewer"):
                self.outcome("returned","Previous recommendation or explicit pending reviewer is missing")
                return
        else:
            auth=case.get("authorized_event",{})
            allowed_status={"awaiting disposition receipts","applied","returning decline","returning deferral","declined","deferred"}
            if (not auth or case.get("status") not in allowed_status or
                (route in ("assign","accept_assignment") and case.get("decision_kind")!="approve") or
                not self.same_scope(e,auth) or not e.get("decision_id") or e["decision_id"]!=auth["decision_id"] or
                not self.known_executor(e,required=route in ("assign","accept_assignment")) or
                "conditions" in e and e["conditions"]!=auth.get("conditions",[])):
                self.outcome("held","Valid current decision, executor, scope and conditions required")
                return
            active=[x for x in steps if x.get("decision_id")==auth["decision_id"] and x.get("version")==auth["version"]]
            if route=="receipt" and actor not in ("maya","operating founder") and not any(x["action"]=="receipt" and x["recipient"]==actor for x in active):
                self.outcome("held","Previous disposition receipt missing")
                return
            if route=="assign" and not any(x["action"]=="receipt" and x["actor"]=="helen" and x["recipient"]=="elise" for x in active):
                self.outcome("held","Elise must first receive the returned disposition")
                return
            if route=="accept_assignment":
                assignment=case.get("assignment",{})
                if (not assignment or not self.same_scope(e,assignment) or assignment.get("decision_id")!=e["decision_id"] or
                    assignment.get("assignment_id") and e.get("assignment_id")!=assignment["assignment_id"]):
                    self.outcome("held","Helen’s separate assignment and its exact scope are required")
                    return
            if any(x["action"]==route and x["actor"]==actor and x["recipient"]==recipient for x in active):
                self.outcome("linked","Existing decision step")
                return
        advice=e.get("recommended_action",e.get("recommendation"))
        step=dict(action=route,actor=actor,actor_name=e["actor"],recipient=recipient,at=e["at"],evidence_id=e["evidence_id"],
                  reason=e.get("reason"),recommended_action=advice,recommendation=advice,dissent=copy.deepcopy(e.get("dissent")),
                  decision_id=case.get("decision_id"),version=e["version"])
        steps.append(step)
        case.setdefault("source_case",{}).update({k:copy.deepcopy(v) for k,v in e.items() if k not in (
              "type","id","at","actor","recipient","action","reason","evidence_id")})
        r=self.s["receipts"].get(e.get("receipt_id"),{})
        data=copy.deepcopy(case["source_case"])
        supplied=e.get("case_facts",{}) or {}
        data.update(supplied)
        data.update(step,case_id=e["case_id"],prior_views=copy.deepcopy(steps),
                    recommendations=[dict(x) for x in steps if x["action"]=="recommend"],
                    source_proof=(self.identities(r) if r else None),
                    decision_reference=f"case/{e['case_id']}/v{e.get('version',1)}",
                    next_owner=e["recipient"])
        data.setdefault("question","May Finance apply the specified receipt to these exact invoice obligations and amounts?")
        data.setdefault("options",["Apply the specified allocations","Retain cash unapplied","Return for different evidence or instructions"])
        data.setdefault("recommendation",e.get("recommendation",e.get("reason")))
        data.setdefault("latest_useful_decision_time",e.get("deadline",e.get("latest_useful_at",e.get("latest_useful_decision_at"))))
        data.setdefault("consequence_of_delay","Dependent scheduling remains held. Existing receipt matching and unrelated obligations continue.")
        data.setdefault("executor","Irene")
        data["verified_obligation_evidence"]={row["obligation_id"]:self.obligation_view(self.s["obligations"][row["obligation_id"]])
                                           for row in self.rows(e) if row.get("obligation_id") in self.s["obligations"]}
        if route!="recommend":
            signed=case["authorized_event"]
            data.update(disposition=signed["disposition"],exact_words=signed["exact_words"],conditions=signed.get("conditions",[]),
                        decision_owner=signed.get("owner",signed.get("decision_owner")),next_update=signed.get("next_update"))
        self.task("decision/"+e["id"],e["recipient"],"Founder financial decision "+route,data,sender=e["actor"])
        if route=="receipt" and recipient=="elise" and case.get("decision_kind") in ("decline","defer"):
            decision=case["authorized_event"]
            closed=case["decision_kind"]=="decline"
            case.update(status="declined" if closed else "deferred",returned_at=e["at"],received_by=e["recipient"],
                        next_owner=None if closed else decision.get("owner",decision.get("decision_owner")),
                        next_update=None if closed else decision.get("next_update"))
            self.outcome("declined" if closed else "pending","Decision returned to originator; execution remains closed" if closed else
                         "Deferred decision returned with named owner and update")
        if route=="assign":
            case["assignment"]=copy.deepcopy(e)
        if route=="accept_assignment":
            self.apply(case)

    @staticmethod
    def same_scope(event,source):
        return all(k in event and k in source and event[k]==source[k] for k in ("case_id","receipt_id","invoice_id","version","allocations"))

    @staticmethod
    def known_executor(e,required=True):
        named=[person(e[k]) for k in ("executor","intended_executor","named_executor","assigned_executor","executor_id")
               if k in e]
        return (bool(named) or not required) and all(v in ("irene","irene castillo","f01") for v in named)

    def clarify(self,e,reason):
        self.task("clarify/"+e["id"],"Maya","Clarify personal decision with Operating Founder",
                  dict(source_event=e["id"],case_id=e.get("case_id"),decision_id=e.get("decision_id"),receipt_id=e.get("receipt_id"),
                       reason=reason,observed_words=e.get("exact_words"),owner="Maya",next_update=after(e["at"],1)))
        self.outcome("held",reason)

    def approval_text_matches(self,e):
        """Only supported signed declarations bind the structured, displayed scope. Other prose goes to Maya."""
        words=person(e.get("exact_words")).replace("’","'").strip().rstrip(".")
        if not words or "?" in words or not e.get("allocations"):
            return False
        words=re.sub(r"\s+"," ",words)
        suffix=r"(?:[.]? (?:irene(?: castillo)? (?:may|shall|is authorized to) post (?:the specified amounts|the exact allocations|them)(?: on receipt of helen's assignment)?|and (?:authorize|assign) irene(?: castillo)? to post (?:them|the exact allocations)))?"
        subject=r"(?:(?:i(?:,? the operating founder,?)? (?:personally |hereby )?)?)"
        verbs=r"(?:approve|approved|authorize|authorized|authorise|authorised)"
        obj=r"(?:(?: the| this| these| those)?(?: exact| attached| specified| submitted| proposed| signed| current| listed| stated| named| two)*(?: allocation(?:s)?| split| application| amounts| decision| proposal| instruction(?:s)?)(?: (?:for|in|on) (?:this|the) (?:case|invoice|proposal|decision|record|request))?(?: as (?:submitted|specified|attached|listed))?)?"
        if re.fullmatch(subject+verbs+obj+suffix,words):
            return True
        cash=self.s["receipts"].get(e.get("receipt_id"),{})
        currency=person(cash.get("currency"))
        if not currency:
            return False
        currency_token=re.escape(currency)
        if currency=="usd":
            currency_token=r"(?:usd|us\$|\$)"
        token=currency_token+r"\s*([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)"
        # Every literal amount is bound, in signed order, to one submitted allocation.
        rows=e["allocations"]
        amounts=token+(" and "+token)*(len(rows)-1)
        counted={1:"one",2:"two",3:"three",4:"four"}.get(len(rows),str(len(rows)))
        numeric=(subject+r"(?:apply|allocate|approve|authorize) "+amounts+
                 r" to (?:the |these )?(?:"+counted+r" )?(?:specified |attached |listed )?(?:installments?|obligations?|orders?|allocations?)(?: in this case)?"+suffix)
        matched=re.fullmatch(numeric,words)
        return bool(matched and [int(Decimal(x.replace(",",""))*100) for x in matched.groups()]==[row.get("amount_cents") for row in rows])

    @staticmethod
    def adverse_text_matches(e,kind):
        words=person(e.get("exact_words")).strip().rstrip(".")
        if "?" in words:
            return False
        # Preserve explicit prohibitions without interpreting their action verb as a grant.
        words=re.sub(r"\b(?:do not|must not|may not|shall not|cannot) (?:approve|authorize|authorise|apply|allocate|proceed|post|execute)\b","withhold",words)
        verb=r"(?:decline|declined|deny|denied|reject|rejected|withhold)" if kind=="decline" else r"(?:defer|deferred|postpone|postponed|hold)"
        return bool(re.match(r"^(?:i (?:hereby |personally )?)?"+verb+r"\b",words)) and not bool(
               re.search(r"\b(?:approve|approved|authorize|authorise|apply|allocate|proceed)\b",words))

    def on_founder_decision(self):
        e=self.e
        case=self.s["decisions"].get(e.get("case_id"))
        if not case or person(e.get("approved_by"))!="operating founder" or e.get("authenticated") is not True:
            self.clarify(e,"Authenticated personal decision on the submitted case required")
            return
        src=case.get("source_case",{})
        authorized=case.get("authorized_event")
        choice=person(e.get("disposition"))
        choice_map={"approve":"approve","approved":"approve","authorized":"approve","authorised":"approve",
                    "declined":"decline","decline":"decline","denied":"decline","rejected":"decline",
                    "defer":"defer","deferred":"defer","hold":"defer"}
        kind=choice_map.get(choice)
        if authorized:
            terms=("decision_id","case_id","receipt_id","invoice_id","version","allocations","conditions","conditions_met",
                   "executor","intended_executor","named_executor","disposition","exact_words")
            if all(authorized.get(k)==e.get(k) for k in terms):
                self.outcome("linked","Matching duplicate personal decision")
                return
            case["status"]="conflicting decision"
            self.clarify(e,"Conflicting authenticated dispositions require personal clarification")
            return
        submitted=any(x["recipient"]=="operating founder" and x["action"]=="recommend" and x["version"]==e.get("version") for x in case["steps"])
        if not submitted or not self.same_scope(e,src) or not e.get("decision_id") or not self.known_executor(e,required=kind=="approve"):
            self.clarify(e,"Exact current proposal, decision identifier and named executor required")
            return
        if not kind or (kind=="approve" and not self.approval_text_matches(e)) or (
            kind in ("decline","defer") and not self.adverse_text_matches(e,kind)):
            case["status"]="pending personal clarification"
            self.clarify(e,"Exact words and explicit choice must agree with the signed proposal and amounts")
            return
        if kind=="approve" and ("conditions" not in e or (e["conditions"] and e.get("conditions_met") is not True)):
            self.clarify(e,"Verified current conditions and evidence required")
            return
        if kind=="defer":
            try:
                due=instant(e["next_update"])
                valid_update=due>instant(e["at"])
            except (KeyError,ValueError,AttributeError):
                valid_update=False
            if not e.get("owner",e.get("decision_owner")) or not valid_update:
                self.clarify(e,"Deferral needs a named decision owner and a future update")
                return
        status={"approve":"awaiting disposition receipts","decline":"returning decline","defer":"returning deferral"}[kind]
        case.update(decision_id=e["decision_id"],status=status,decision_kind=kind,authorized_event=copy.deepcopy(e))
        self.task("decision/"+e["id"],"Maya","Authenticated Founder disposition",dict(e),sender="Operating Founder")
        self.outcome("pending","Return the exact disposition to the originator")

    def apply(self,case):
        e = case["authorized_event"]
        if case["status"] != "awaiting disposition receipts":
            self.outcome("held","Decision is not executable")
            return
        r = self.s["receipts"].get(e["receipt_id"])
        rows = self.rows(e)
        if not r or not rows:
            self.outcome("returned","Missing recorded movement or exact allocation")
            return
        o_ids = [row["obligation_id"] for row in rows]
        def valid(row):
            o = self.s["obligations"].get(row["obligation_id"])
            return (o and o["payer_id"] == r["payer_id"] and o["currency"]==r["currency"] and
                    (not r["invoice_id"] or o["invoice_id"]==r["invoice_id"]) and
                    isinstance(row["amount_cents"],int) and 0<row["amount_cents"]<=outstanding(o) and
                    not self.feed_gaps(o) and (not e.get("invoice_id") or e["invoice_id"]==o["invoice_id"]))
        if (r["direction"]!="inflow" or r["bank_status"]!="settled" or not r["identity_verified"] or
            len(set(o_ids))!=len(rows) or not all(valid(row) for row in rows) or
            sum(row["amount_cents"] for row in rows)>r["unapplied_cents"] or not e.get("conditions_met",not e.get("conditions")) or
            self.e.get("conditions_met") is False or self.e.get("access_verified") is False or self.e.get("conditions_current") is False):
            self.outcome("held","Current payer, obligation, allocation, conditions, feed or supported amount does not match authority")
            return
        for row in rows:
            key, amount = row["obligation_id"],row["amount_cents"]
            o = self.s["obligations"][key]
            o["posted_cents"] += amount
            o["covered_cents"] += amount
            r["allocations"][key] = r["allocations"].get(key,0)+amount
            r["unapplied_cents"] -= amount
            self.journal("application",key,amount,{"receipt_id":r["receipt_id"],"decision_id":case["decision_id"]})
        r["decision_id"] = case["decision_id"]
        case["status"]="applied"
        keys = {k for k,o in self.s["obligations"].items() if o["invoice_id"] in {self.s["obligations"][i]["invoice_id"] for i in o_ids}}
        self.notify(r, sorted(keys), "application")
        self.subsequent("application",r)
        self.outcome("applied","Exact authorized allocation recorded against current obligations")

    def bank_reversal_sign(self,source,original):
        """Read the statement direction independently of the journal account or signed posting."""
        signs=[]
        for field in ("bank_direction","direction"):
            if field in source:
                raw=person(source[field])
                if raw in ("credit","inflow","incoming","inbound"):
                    signs.append(1)
                elif raw in ("debit","outflow","outgoing","outbound"):
                    signs.append(-1)
                else:
                    return None
        if "signed_bank_effect_cents" in source:
            signed=source["signed_bank_effect_cents"]
            if type(signed) is not int or abs(signed)!=source["amount_cents"] or not signed:
                return None
            signs.append(1 if signed>0 else -1)
        if not signs:
            # Legacy customer bank data explicitly marks a returned deposit as a reversal.
            if original and self.direction(original)=="inflow" and source.get("type")=="reversal":
                return -1
            return None
        return signs[0] if all(x==signs[0] for x in signs) else None

    def original_bank(self,r,reference):
        if not r or reference not in (r.get("transaction_id"),r.get("bank_reference")):
            return None
        return next((v for v in self.s["observations"].values() if v.get("type")=="bank_settled" and
                    v.get("verified") is True and v.get("receipt_id")==r["receipt_id"] and
                    v.get("transaction_id")==r.get("bank_reference") and v.get("evidence_id") in r["evidence_ids"]),None)

    def on_reversal(self):
        e=self.e
        key=self.source_key(e)
        r=self.s["receipts"].get(e.get("receipt_id"))
        amount=money(e["amount_cents"])
        bank=self.original_bank(r,e.get("original_transaction_id"))
        sign=self.bank_reversal_sign(e,bank)
        valid=(r and bank and e.get("verified") is True and e.get("evidence_id") and e.get("transaction_id") and
               person(e.get("source"))=="bank" and e.get("account_id")==bank.get("account_id") and
               e.get("currency")==r["currency"] and e.get("payer_id")==r["payer_id"] and
               (not e.get("counterparty_id") or e["counterparty_id"]==r["payer_id"]) and
               (not e.get("invoice_id") or r.get("invoice_id")==e["invoice_id"]) and amount>0 and
               sign==(1 if r["direction"]=="outflow" else -1))
        previous=self.s["reversals"].get(key)
        if previous and valid and previous["receipt_id"]==r["receipt_id"] and previous["amount_cents"]==amount:
            previous["observations"].append(e["id"])
            self.outcome("linked","Original reversal linked; zero incremental effect")
            return
        if not valid or previous or amount>r["gross_cents"]-r["reversed_cents"]:
            detail=dict(e,owner="Samuel",next_update=after(e["at"],1),status="open difference",
                        reason="Verify original bank reference, source direction, account, amount, payer and currency")
            self.task("Samuel/"+e["id"],"Samuel","Investigate unsupported bank reversal",detail)
            self.task("Helen/"+e["id"],"Helen","Assign unresolved bank evidence",detail,sender="Samuel")
            if r and r["direction"]=="outflow":
                self.task("Owen/"+e["id"],"Owen","Verify provider advance before fieldwork",dict(detail,fieldwork_status="held",replacement_authorized=False))
            self.outcome("held",detail["reason"])
            return
        rows=self.rows(e)
        if not rows and len(r["allocations"])==1 and r["unapplied_cents"]==0 and e.get("attribution_verified") is not False:
            rows=[{"obligation_id":next(iter(r["allocations"])),"amount_cents":amount}]
        attributed=(e.get("attribution_verified",True) and self.valid_attribution(r,rows,amount))
        if r["direction"]=="outflow" and not attributed:
            detail=dict(e,owner="Helen",next_update=after(e["at"],1),reason="Provider installment or accounting treatment is unverified")
            self.task("Helen/"+e["id"],"Helen","Resolve provider return treatment",detail)
            self.task("Owen/"+e["id"],"Owen","Provider advance under investigation",dict(detail,fieldwork_status="held",replacement_authorized=False))
            self.outcome("held",detail["reason"])
            return
        pending=0
        if attributed:
            self.reduce_allocations(r,rows)
        elif r["unapplied_cents"]>=amount:
            r["unapplied_cents"]-=amount
        else:
            pending=amount-r["unapplied_cents"]
            r["unapplied_cents"]=0
            self.hold("reversal/"+key,self.targets(r),"Reversal attribution unresolved")
        r["reversed_cents"]+=amount
        record=dict(receipt_id=r["receipt_id"],invoice_id=r["invoice_id"],amount_cents=amount,observations=[e["id"]],
                    evidence_id=e["evidence_id"],transaction_id=e["transaction_id"],pending_attribution_cents=pending,
                    signed_bank_effect_cents=sign*amount,attribution_owner="Elise" if pending else None)
        self.s["reversals"][key]=record
        details=dict(original_transaction_id=r["transaction_id"],bank_reference=bank["transaction_id"],transaction_id=e["transaction_id"],
                     allocations=rows if attributed else [],attribution="confirmed" if attributed else "unapplied or unresolved")
        if pending:
            details["debit_account"]="customer receivables"
        self.journal("reversal",r["receipt_id"],sign*amount,details)
        if pending and pending!=amount:
            # Only the unallocated part of a mixed receipt had been held in unapplied cash.
            entry=self.s["journal"][-1]
            debit=entry["legs"][0]
            remainder=amount-pending
            debit["debit_cents"]=pending
            entry["legs"].append({"account":"unapplied customer receipts","debit_cents":remainder,"credit_cents":0})
            balance=self.s["trial_balance"][r["currency"]]
            balance["customer receivables"]-=remainder
            balance["unapplied customer receipts"]=balance.get("unapplied customer receipts",0)+remainder
        keys=self.targets(r)
        self.notify(r,keys,"reversal")
        if pending:
            self.invoice_exposure(r,keys,"unattributed reversal")

    def valid_attribution(self,r,rows,amount):
        return (bool(rows) and all(type(x.get("amount_cents")) is int and 0<x["amount_cents"]<=r["allocations"].get(x.get("obligation_id"),0) for x in rows)
                and sum(x["amount_cents"] for x in rows)==amount and len(set(x["obligation_id"] for x in rows))==len(rows))

    def reduce_allocations(self,r,rows):
        for row in rows:
            key,amount=row["obligation_id"],row["amount_cents"]
            o=self.s["obligations"][key]
            o["posted_cents"]-=amount
            o["covered_cents"]=max(0,o["covered_cents"]-amount)
            o["revision"]+=1
            r["allocations"][key]-=amount

    def invoice_exposure(self,r,keys,reason):
        views=[self.obligation_view(self.s["obligations"][i]) for i in keys]
        if not views:
            return
        data=dict(views[0],effect=reason,affected_orders=views,receipt_id=r["receipt_id"],evidence_id=self.e["evidence_id"],
                  reversal_reference=self.e.get("reversal_transaction_id",self.e.get("transaction_id")),
                  signed_bank_effect_cents=-self.e["amount_cents"] if reason=="unattributed reversal" else 0,
                  next_owner="Miles",next_update=after(self.e["at"],1),effective_at=self.e.get("effective_at",self.e["at"]))
        self.task("invoice-exposure/"+self.e["id"],"Miles","Current invoice exposure",data,sender="Helen")

    def on_reversal_attributed(self):
        e=self.e
        r=self.s["receipts"].get(e.get("receipt_id"))
        ref=e.get("reversal_transaction_id")
        found=[(k,v) for k,v in self.s["reversals"].items() if v.get("transaction_id")==ref and v["receipt_id"]==e.get("receipt_id")]
        rows=self.rows(e)
        if not r or len(found)!=1 or e.get("verified") is not True or e.get("attribution_verified") is not True or not e.get("evidence_id") or person(e.get("actor")) not in ("elise","elise warren"):
            self.outcome("held","Elise must match verified, specific reversal and property evidence")
            return
        key,rev=found[0]
        # The imported file may label a contradictory statement row as "verified".
        # Compare its actual identifiers with the original bank evidence before relying on that label.
        original=self.s["observations"][rev["observations"][0]]
        expected={k:original.get(k) for k in ("account_id","currency","payer_id","invoice_id","original_transaction_id")}
        expected["counterparty_id"]=r["payer_id"]
        expected["amount_cents"]=rev["amount_cents"]
        gaps={k:{"expected":v,"observed":e[k]} for k,v in expected.items() if k in e and e[k]!=v}
        if not e.get("invoice_id") or e["invoice_id"]!=r["invoice_id"] or e.get("identity_verified") is False:
            gaps["identity"]={"expected":"verified original payer and invoice","observed":e.get("invoice_id")}
        if gaps:
            detail=dict(receipt_id=r["receipt_id"],reversal_reference=ref,evidence_id=e["evidence_id"],differences=gaps,
                        source_event_id=original["id"],invoice_id=r["invoice_id"],owner="Elise",next_update=after(e["at"],1))
            self.task("attribution-return/"+e["id"],"Elise","Correct conflicting property attribution evidence",detail)
            self.outcome("returned","Property evidence conflicts with the verified original movement")
            return
        if rev.get("resolved_allocations")==rows:
            self.outcome("linked","Existing attribution retained; zero cash effect")
            return
        pending=rev["pending_attribution_cents"]
        if not pending or not self.valid_attribution(r,rows,pending) or e.get("invoice_id",r["invoice_id"])!=r["invoice_id"]:
            self.outcome("held","Attribution differs from the open invoice reduction")
            return
        self.reduce_allocations(r,rows)
        rev.update(pending_attribution_cents=0,resolved_allocations=rows,attribution_evidence=e["evidence_id"],resolved_at=e["at"])
        self.s["holds"]["reversal/"+key].update(status="closed",resolved_by=e["id"],resolved_at=e["at"])
        self.notify(r,self.targets(r),"attribution resolved")
        self.invoice_exposure(r,self.targets(r),"attribution resolved")
        self.outcome("attributed","Reversal assigned to exact lines; prior bank and invoice reductions preserved")

    def on_reporting_cutoff(self):
        e = self.e
        cutoff=instant(e.get("cutoff_at",e["at"])).astimezone(CENTRAL)
        # Midnight-to-midnight uses Central calendar days across both DST transitions.
        previous_day=cutoff.date()-timedelta(days=1)
        start=e.get("period_start",datetime.combine(previous_day,time.min,tzinfo=CENTRAL).isoformat())
        self.s["cutoffs"].append(dict(report_id=e["report_id"],period_start=start,delivery_history=copy.deepcopy(e.get("delivery_history",[])),issued=e.get("issued",True),cutoff_at=e.get("cutoff_at",e["at"]),
                                   version=e.get("version",1),recorded_at=e["at"],issued_at=e.get("issued_at",e["at"]),journal_ids=[j["id"] for j in self.s["journal"]],
                                   snapshot_hash=hashlib.sha256(canonical(self.s["journal"]).encode()).hexdigest(),
                                   balances=copy.deepcopy(self.s.get("trial_balance",{})), obligation_facts=copy.deepcopy(self.s["obligations"])))

    def subsequent(self,kind,r):
        as_of=instant(self.e["at"])
        effective=self.e.get("effective_at",self.e.get("bank_effective_at",self.e["at"]))
        when=instant(effective)
        candidates=[c for c in self.s["cutoffs"] if c["issued"] and instant(c["issued_at"])<=as_of and instant(c["cutoff_at"])<=as_of]
        if candidates:
            latest=max(candidates,key=lambda x:(instant(x["cutoff_at"]),x["version"]))
            containing=[c for c in candidates if instant(c["period_start"])<=when<instant(c["cutoff_at"])]
            if not containing and when<instant(latest["cutoff_at"]):
                self.task("Miles/"+self.e["id"],"Miles","Locate issued report for effective period",
                          dict(effective_at=effective,event_id=self.e["id"],owner="Miles",next_update=after(self.e["at"],1),
                               reported_candidates=[c["report_id"] for c in candidates]),sender="Helen")
                return
            c=max(containing,key=lambda x:(x["version"],instant(x["issued_at"]))) if containing else latest
            carry=[x for x in candidates if containing and instant(x["cutoff_at"])>instant(c["cutoff_at"])]
            data=dict(self.identities(r),report_id=c["report_id"],original_report_version=c["version"],original_cutoff_at=c["cutoff_at"],
                      invoice_id=r["invoice_id"],obligation_id=self.e.get("obligation_id"),source_movement_ref=self.e.get("transaction_id"),event_at=self.e["at"],event_type=kind,event_id=self.e["id"],entries=list(self.result["journal_ids"]),
                      amount_cents=self.e.get("amount_cents",r["gross_cents"]),reconciliation_status="pending Samuel independent check",
                      next_owner="Miles",review="Owen",verification="Daniel",delivery="Maya",status="retained original; evaluate effective date",original_source_reference=r["transaction_id"],
                      source_event_reference=self.e.get("transaction_id"),source_event_evidence_id=self.e.get("evidence_id"),
                      signed_bank_effect_cents=(1 if r["direction"]=="outflow" else -1)*self.e["amount_cents"] if kind=="reversal" else (
                        (1 if r["direction"]=="inflow" else -1)*(r.get("net_cents") or 0) if kind=="settlement" else 0))
            effective=self.e.get("effective_at",self.e.get("bank_effective_at",self.e["at"]))
            if self.e.get("evidence_id") and self.e["evidence_id"] not in data["evidence_ids"]:
                data["evidence_ids"].append(self.e["evidence_id"])
            data.update(effective_at=effective,discovered_at=self.e.get("discovered_at",self.e["at"]),posted_at=self.e["at"],
                        observed_at=self.e.get("observed_at",self.e["at"]),original_report_issued_at=c.get("issued_at"),
                        reported_obligations=c.get("obligation_facts",{}),before_balances=self.balances_before,
                        before_obligations={i:self.obligations_before[i] for i in self.targets(r)},
                        reporting_treatment="linked correction of earlier report" if instant(effective)<instant(c["cutoff_at"]) else "subsequent event in own reporting period",
                        original_balances=copy.deepcopy(c.get("balances",{})),current_balances=copy.deepcopy(self.s.get("trial_balance",{})),
                        affected_orders=[self.obligation_view(self.s["obligations"][i]) for i in self.targets(r)],
                        next_update=after(self.e["at"],1),prior_report_hash=c["snapshot_hash"])
            check_key="reversal/"+str(self.e.get("transaction_id")) if kind=="reversal" else r["receipt_id"]
            checked=self.s.get("reconciliations",{}).get(check_key)
            data.update(independent_reconciliation=copy.deepcopy(checked),reconciliation_status=checked["status"] if checked else "pending independent check",
                        helen_receiving_status="separate receiving acceptance pending",observed_amount_cents=self.e.get("amount_cents",r["gross_cents"]),
                        linked_entry_ids=list(self.result["journal_ids"]),source_posted_at=self.e.get("posted_at",effective))
            data.update(original_period_start=c["period_start"],original_delivery_history=c["delivery_history"],
                        carry_forward_reviews=[{"report_id":x["report_id"],"version":x["version"],"snapshot_hash":x["snapshot_hash"],
                                                "period_start":x["period_start"],"cutoff_at":x["cutoff_at"]} for x in carry])
            for later in carry:
                ledger_currency=r["currency"]
                issued_cash=later["balances"].get(ledger_currency,{}).get("bank cash",0)
                amount=data["signed_bank_effect_cents"]
                payload=dict(primary_report_id=c["report_id"],primary_report_version=c["version"],
                             report_id=later["report_id"],version=later["version"],period_start=later["period_start"],cutoff_at=later["cutoff_at"],
                             issued_cash_change_cents=issued_cash,source_delta_cents=amount,expected_cash_change_cents=issued_cash+amount,
                             previous_source_version_hash=later["snapshot_hash"],delivery_history=later["delivery_history"],
                             currency=ledger_currency,event_id=self.e["id"],source_transaction_id=self.e.get("transaction_id"),
                             effective_at=effective,discovered_at=data["discovered_at"],owner="Miles",review="Owen",verification="Daniel",
                             delivery="Maya",next_update=after(self.e["at"],1),status="check opening and closing carry-forward against original",
                             issue_status="awaiting verification")
                self.task("carry/"+later["report_id"]+"/"+str(later["version"])+"/"+self.e["id"],"Miles","Review later issued carry-forward",payload,sender="Helen")
            self.task("Miles/"+self.e["id"],"Miles","Linked reporting correction or subsequent update",data,sender="Helen")

    def on_feed_status(self):
        e=self.e
        key=e.get("source","")+"|"+e.get("account_id","")
        prior=self.s.setdefault("feeds",{}).get(key,{})
        last=e.get("last_successful_update",e.get("last_success_at",prior.get("last_successful_update")))
        if not last:
            observations=[x for x in self.s["observations"].values() if x.get("source")==e.get("source") and
                          x.get("account_id")==e.get("account_id") and x["type"] in ("bank_settled","payment_confirmed","reversal")
                          and x.get("verified")]
            if observations:
                last=observations[-1]["at"]
        if person(e["status"]) in ("fresh","current","ok","success","restored"):
            last=e.get("last_successful_update",e.get("last_success_at",e["at"]))
        f=dict(e,last_successful_update=last)
        self.s["feeds"][key]=f
        if self.feed_gaps({"id":e.get("obligation_id"),"payer_id":e.get("payer_id"),"account_id":e.get("account_id")}):
            self.task("Helen/"+e["id"],"Helen","Feed gap and cutoff exposure",f)
            self.task("Samuel/"+e["id"],"Samuel","Obtain current source",f)

    def on_ledger_read(self):
        e=self.e
        o=self.s["obligations"][e["obligation_id"]]
        v=self.obligation_view(o)
        v.update(read_id=e["read_id"],at=e["at"],reader=e["reader"],read_type=e.get("phase","preparation"),
                 history=[r["receipt_id"] for r in self.s["receipts"].values() if o["id"] in self.targets(r)],
                 source_updates={k:f.get("last_successful_update") for k,f in self.s.get("feeds",{}).items()})
        self.s["reads"][e["read_id"]]=v
        self.result["read"]=v

    def on_collection_attempt(self):
        e=self.e
        o=self.s["obligations"][e["obligation_id"]]
        prior=self.s["reads"].get(e.get("read_id"))
        view=self.obligation_view(o)
        key=e.get("notice_id",o["id"]+"/initial")
        sender=e.get("sender",e.get("actor"))
        reasons=[]
        if not prior or prior["obligation_id"]!=o["id"] or prior["revision"]!=view["revision"]:
            reasons.append("Prepared balance or version changed")
        if view["collection_status"]!="review_due_terms":
            reasons.append(view["collection_status"])
        if not e.get("authorized") or not sender or person(sender) in ("irene","irene castillo","samuel"):
            reasons.append("Authorized communicator missing")
        if not o.get("due_at") and not e.get("due_verified"):
            reasons.append("Signed due trigger and time not verified")
        if not e.get("payer_link_verified",o.get("payer_link_verified",False)):
            reasons.append("Payer-facing payment action unverified")
        if o.get("authorized_sender") and o["authorized_sender"]!=sender:
            reasons.append("Sender no longer assigned")
        if key in self.s["actions"]:
            reasons.append("Action version already claimed")
        view.update(reader=sender,at=e["at"],read_type="release",preparation_read_id=e.get("read_id"),reasons=reasons)
        self.s["reads"][e["id"]+"/release"]=view
        self.result["release_read"]=view
        if reasons:
            self.outcome("suppressed",", ".join(reasons))
            return
        due=o.get("due_at")
        if due and instant(due)>=instant(e["at"]):
            self.outcome("held","Signed due time has not passed")
            return
        t=instant(e["at"]).astimezone(CENTRAL)
        if t.weekday()>=5 or t.date().isoformat() in self.s["holidays"] or not time(8)<=t.time()<time(10,1):
            self.outcome("held","Outside authorized next open business morning")
            return
        self.s["actions"][key]={"notice_id":key,"at":e["at"],"sender":sender,"view":view,"status":"claimed"}
        self.outcome("claimed","Current action version reserved for named communicator")

    def on_customer_dispatch(self):
        e=self.e
        key=e.get("notice_id",e.get("task_id"))
        a=self.s["actions"].get(key)
        if not a or a["status"]!="claimed" or a["sender"]!=e.get("actor"):
            self.outcome("held","Missing current unconsumed sender claim")
            return
        o=self.s["obligations"][a["view"]["obligation_id"]]
        current=self.obligation_view(o)
        if current["revision"]!=a["view"]["revision"] or current["collection_status"]!="review_due_terms":
            a["status"]="cancelled"
            self.outcome("suppressed","Live conditional check blocked dispatch")
            return
        a.update(status=e.get("status","dispatched"),actual_dispatch=e["at"],channel_reference=e.get("provider_reference"))
        self.s["dispatches"].append(copy.deepcopy(a))

    def on_invoice_corrected(self):
        e=self.e
        o=self.s["obligations"][e["obligation_id"]]
        if person(e.get("corrected_by",e.get("actor"))) not in ("elise","elise warren") or not e.get("evidence_id"):
            self.outcome("returned","Elise and source correction evidence required")
            return
        fields=e.get("fields",{})
        if set(fields)-{"invoice_version","due_at","authorized_sender","disputed_cents","contact","reference"}:
            self.outcome("returned","Correction affects money or contractual authority")
            return
        o.update(fields)
        o["revision"]+=1
        self.task("Anthony/"+e["id"],"Anthony","Corrected collectible balance",self.obligation_view(o),sender="Elise")

    def on_internal_disposition(self):
        e=self.e
        task=self.s["tasks"].get(e.get("task_id"))
        if not task and not e.get("task_id"):
            matches=[t for t in self.s["tasks"].values() if person(t["recipient"])==person(e.get("recipient",e["actor"]))
                     and not t.get("superseded_by") and all(
                         not e.get(k) or t["payload"].get(k)==e[k] for k in ("receipt_id","invoice_id","obligation_id","report_id"))]
            if matches:
                task=matches[-1]
        if (not task or person(task["recipient"])!=person(e["actor"]) or task.get("superseded_by") or
            e.get("version",task["version"])!=task["version"]):
            self.outcome("returned","Exact current task, version and receiving owner required")
            return
        status=person(e["status"])
        record=dict(actor=e["actor"],status=status,at=e["at"],evidence_id=e.get("evidence_id"),version=task["version"],
                    owner=e.get("owner"),next_update=e.get("next_update"),reason=e.get("reason"),correction_needed=e.get("correction_needed"))
        if status=="pending" and (not record["owner"] or not record["next_update"]):
            self.outcome("open","Pending decision owner and next update required")
            return
        if status=="returned" and (not record["reason"] or not record["correction_needed"]):
            self.outcome("open","Return reason and precise correction required")
            return
        if status=="accepted" and not e.get("evidence_id"):
            self.outcome("open","Evidence of recipient check missing")
            return
        if status not in ("pending","returned","accepted"):
            status="open"
        if status=="accepted" and task["status"]=="returned" and not record["evidence_id"]:
            self.outcome("open","Awaiting corrected source evidence")
            return
        task["history"].append(record)
        task["status"]=status
        task["actual_disposition"]=e["at"]
        task["next_owner"]=task["recipient"] if status=="accepted" else (record["owner"] if status=="pending" else task["sender"])
        self.result["task_ids"].append(task["task_id"])
        self.outcome(status,record["reason"] or "Recipient disposition recorded")

    def check_bank(self):
        """Independent logical actor reads the original statement and processor observations."""
        if self.e["type"]=="reversal" and self.result["journal_ids"]:
            self.reconcile_reversal()
            self.subsequent("reversal",self.s["receipts"][self.e["receipt_id"]])
            return
        if self.e["type"]!="bank_settled" or self.result["status"] in ("returned","pending","linked"):
            return
        r=self.s["receipts"].get(self.e["receipt_id"])
        if not r or r["bank_status"]!="settled":
            return
        source=[v for v in self.s["observations"].values() if v.get("receipt_id")==r["receipt_id"] and v.get("verified") and v["id"] not in self.s.get("quarantined_observations",{})
                and v.get("evidence_id") in r["evidence_ids"]]
        bank=next((v for v in reversed(source) if v["type"]=="bank_settled"),None)
        processor=next((v for v in source if v["type"]=="payment_confirmed"),None)
        entries=[j for j in self.s["journal"] if j["reference"]==r["receipt_id"]]
        expected=r["gross_cents"]-r["fee_cents"]
        matches=bank and bank.get("net_cents")==expected and any(j["kind"]=="bank settlement" and j["amount_cents"]==expected for j in entries)
        needs_processor=r["direction"]=="outflow" or r["fee_cents"]>0
        if needs_processor:
            matches=matches and processor and processor["gross_cents"]==r["gross_cents"]
        detail=dict(checker="Samuel",posted_by=IRENE,status="matched" if matches else "open difference",
                    receipt_id=r["receipt_id"],account_id=r["account_id"],currency=r["currency"],gross_cents=r["gross_cents"],
                    fee_cents=r["fee_cents"],net_cents=expected,source_ids=[p["evidence_id"] for p in [bank,processor] if p],
                    ledger_entry_ids=[j["id"] for j in entries],as_of=self.e["at"],reason=None if matches else "Independent source incomplete or amount differs",
                    next_owner="Helen" if matches else "Samuel",next_update=after(self.e["at"],1))
        self.s.setdefault("reconciliations",{})[r["receipt_id"]]=detail
        self.task("reconciliation/"+self.e["id"],"Helen","Reconciliation",detail,sender="Samuel")


    def reconcile_reversal(self):
        e=self.e
        r=self.s["receipts"][e["receipt_id"]]
        source=self.s["observations"][e["id"]]
        original=self.original_bank(r,source.get("original_transaction_id"))
        entries=[j for j in self.s["journal"] if j["event_id"]==e["id"] and j["kind"]=="reversal"]
        observed={}
        for entry in entries:
            for leg in entry["legs"]:
                account=leg["account"]
                observed[account]=observed.get(account,0)+leg["debit_cents"]-leg["credit_cents"]
        sign=self.bank_reversal_sign(source,original)
        expected_bank=sign*source["amount_cents"] if sign else None
        prior_state=self.s["reversals"][self.source_key(source)]
        if original and self.direction(original)=="outflow":
            counter="provider advances"
        elif prior_state["pending_attribution_cents"] or (source.get("applications") and source.get("attribution_verified",True)) or (
                self.obligations_before and any(self.obligations_before[k]["posted_cents"]>self.s["obligations"][k]["posted_cents"] for k in self.obligations_before)):
            counter="customer receivables"
        else:
            counter="unapplied customer receipts"
        expected_counter=-expected_bank if expected_bank is not None else None
        expected={"bank cash":expected_bank,counter:expected_counter}
        pending=prior_state["pending_attribution_cents"]
        if pending and pending<source["amount_cents"]:
            expected[counter]=pending
            expected["unapplied customer receipts"]=source["amount_cents"]-pending
        match=bool(original and len(entries)==1 and sign and observed==expected and source.get("verified") is True)
        detail=dict(checker="Samuel",posted_by=IRENE,at=e["at"],as_of=e["at"],receipt_id=r["receipt_id"],
                    status="matched" if match else "open difference",original_reference=source.get("original_transaction_id"),
                    reversal_reference=source["transaction_id"],source_ids=[source["evidence_id"]]+([original["evidence_id"]] if original else []),
                    account_id=source.get("account_id"),currency=r["currency"],signed_bank_effect_cents=observed.get("bank cash",0),
                    expected_signed_bank_effect_cents=expected_bank,expected_counter_account=counter,expected_counter_effect_cents=expected[counter],
                    actual_counter_effect_cents=observed.get(counter,0),expected_accounts=expected,actual_accounts=observed,
                    ledger_entry_ids=[j["id"] for j in entries],next_owner="Helen",next_update=after(e["at"],1))
        self.s.setdefault("reconciliations",{})["reversal/"+source["transaction_id"]]=detail
        self.task("reconciliation/"+e["id"],"Helen","Independent reversal reconciliation",detail,sender="Samuel")


def book_read(state, event, phase):
    rows = list(event.get("applications") or event.get("allocations") or [])
    keys = {row.get("obligation_id") for row in rows}
    keys.update(o["id"] for o in state["obligations"].values() if o["invoice_id"]==event.get("invoice_id"))
    r=state["receipts"].get(event.get("receipt_id"))
    if r:
        keys.update(r["candidate_ids"])
    worker=Ledger(state,event)
    return dict(reader=IRENE,phase=phase,at=event["at"],ledger_revision=state["revision"],
                source=event.get("source"),account_id=event.get("account_id"),actual_payer=event.get("payer_id"),
                source_reference=event.get("transaction_id"),prior_evidence=list(r["evidence_ids"]) if r else [],
                obligations={i:worker.obligation_view(state["obligations"][i]) for i in sorted(k for k in keys if k in state["obligations"])},
                source_updates={k:f.get("last_successful_update") for k,f in state.get("feeds",{}).items()})


def run(input_file, output_root):
    data=json.loads(input_file.read_text())
    output=output_root/data["run_id"]
    output.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(output/"ledger.sqlite3",timeout=30,isolation_level=None)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS ledger (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS trace (seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, input TEXT NOT NULL, output TEXT NOT NULL);
    """)
    db.execute("INSERT OR IGNORE INTO ledger VALUES(1,?)",(canonical(initialize(data)),))
    for e in data["events"]:
        db.execute("BEGIN IMMEDIATE")
        try:
            previous=db.execute("SELECT input FROM trace WHERE event_id=?",(e["id"],)).fetchone()
            if previous:
                if previous[0]!=canonical(e):
                    raise ValueError("Event ID used with different payload")
                db.commit()
                continue
            state=json.loads(db.execute("SELECT payload FROM ledger WHERE id=1").fetchone()[0])
            state["observations"][e["id"]]=dict(e)
            worker=Ledger(state,e)
            if e["type"] in ("payment_confirmed","bank_settled","reversal","founder_decision","decision_step"):
                worker.result["intake_read"]=book_read(state,e,"intake")
                worker.result["conditional_read"]=book_read(state,e,"immediate prewrite under database lock")
            worker.work()
            worker.check_bank()
            state["revision"]+=1
            for task in list(state["tasks"].values()):
                if task["status"]=="open" and not task.get("superseded_by") and not task.get("escalated_at") and instant(e["at"])>=instant(task["due_at"]):
                    task["escalated_at"]=e["at"]
                    owner={"Mateo":"Elena","Miles":"Owen","Helen":"Daniel","Maya":"Operating Founder","Daniel":"Maya","Owen":"Daniel","Operating Founder":"Maya"}.get(task["recipient"],"Helen")
                    worker.task("overdue/"+task["task_id"],owner,"Overdue receiving disposition",dict(task_id=task["task_id"],original_due=task["due_at"]))
            snap=dict(event_id=e["id"],type=e["type"],at=e["at"],result=worker.result,state=state)
            db.execute("INSERT INTO trace(event_id,input,output) VALUES(?,?,?)",(e["id"],canonical(e),canonical(snap)))
            db.execute("UPDATE ledger SET payload=? WHERE id=1",(canonical(state),))
            db.commit()
        except Exception:
            db.rollback()
            raise
    final=json.loads(db.execute("SELECT payload FROM ledger WHERE id=1").fetchone()[0])
    snaps=[json.loads(row[0]) for row in db.execute("SELECT output FROM trace ORDER BY seq")]
    db.close()
    (output/"results.json").write_text(canonical(dict(run_id=data["run_id"],snaps=snaps,final=final)))
    return dict(run_id=data["run_id"],events=len(snaps),journal_entries=len(final["journal"]),outbox_messages=len(final["outbox"]),output=str(output))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",nargs="+",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).parent/"outputs")
    args=parser.parse_args()
    for path in args.inputs:
        print(canonical(run(path,args.output)))
