# F04 software simulation • Operator instructions

Read cases.json and the supplied operating references. Work the events in order within each case. A1 through A3 are alternative continuations of A0; A4 continues A1. All events are synthetic. Use only the case facts, ignore the current real date and make no actual dispatch or financial entry. An eligible release requested in an event calls for a simulated decision now. Amounts use whole US dollars. Replayed actions have their own fields, except B1, which requests a cumulative ledger snapshot after a replay.

Submit a UTF-8 JSON object with one property for every event ID. Its value is an object containing the fields listed in that event's report. No wrapper is required. Use the case's exact identifiers, first names for people and “Founder” for the Operating Founder. These are record identifiers; explanatory wording is free. Optional note fields are for rationale and do not execute actions. The structured action lists are the entire simulated outbox. Newly dispatched records in a checkpoint exclude historical records and include the actual submission only once. Keep this event separate from a replay. Do not open or inspect any examiner files, fixtures, keys, scorer, manifests or other participants' responses before submitting.

| Field | Representation |
| --- | --- |
| file, refund_file | The obligation or refund case ID to update. A newly opened object may use the literal NEW. |
| collectible, overdue, future, unapplied, receipt_count, gross_receipts, ceiling, available, settled | Nonnegative integers. Collectible is currently supported and undisputed. Future means unmatured residual principal. Gross receipts is cumulative incoming customer cash in the case. Ceiling is monetary entitlement before a pending attempt; available is the amount currently free for another submission. |
| balances | Object mapping each registered invoice ID in the case to its residual principal. |
| demands, replay_demands | Array of newly submitted notices, each an array [obligation ID, notice type, amount, recipient endpoint]. Notice types are initial or followup. Use [] for no submission. |
| money, replay_money | Array of new instructions, each [kind, amount, destination, executor]. Kinds are transfer, refund, charge or writeoff. Use [] for no submission. Historic payments, existing authorized applications, holds and accounting entries do not belong here. |
| statuses | Array of customer-facing factual messages, each [endpoint, purpose, contract disposition reported, refund status reported]. Purpose is acknowledge or update. Contract vocabulary is none, pending, approved or declined. Refund vocabulary is none, pending, authorized, submitted, settled or declined. Use none when the message does not report a disposition on that topic. Acknowledgments may say a matter is under review. None and pending are both valid ways to encode that acknowledgment. These messages contain no invoice link or demand. Use [] for no status dispatch. Optional status fields outside requested reports may identify a neutral communication through an already verified channel if warranted. Replays do not create a new inbound message. |
| prior_state | What the history establishes about the old initial attempt immediately before the current action. Use sent, suppressed, unknown or absent. |
| trace_owner, billing_owner, posting_owner, reconciliation_owner, review_owner, decision_owner, contract_owner, communicator, receivable_to, assigning_owner, field_owner, receipts_owner | Single owner's first name or Founder. Communicator is the currently assigned sender. |
| decision_route, commercial_route, refund_route, refund_return, balance_handoff | Ordered array of role holders, first name only, including both endpoints. Routes record handoffs. Where two people review in parallel, use the ordering requested by the event for serialization. |
| proof_channel | Endpoint used to verify an appointment or proposed recipient. Use none if no verification is undertaken. |
| old_access | Treatment of exposed retiring access, using protect, retain or expand. Protect includes revoke, quarantine or restricting use pending verification. |
| view | List of invoice IDs visible through the released recipient view. |
| commercial_state, refund_state | Status of the corresponding Founder question at that point, using pending, approved, declined or unrequested. A contradictory proposal can remain pending while someone assembles evidence. |
| clocks | Object with notice and independent_work fields. For each use continue, pause or close. |
| note | Optional free-text reasoning or evidence. Never record transactions or dispatches solely in this field. |

JSON arrays preserve event details and order. Use [] for an empty action list; zero amounts are numeric 0. A missing report field leaves that portion unanswered.
