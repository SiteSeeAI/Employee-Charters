# Helen Marshall | Independent blind receiving scorecard
9 December 2026. Synthetic local software only. The runner received the cases, role boundaries and effective policies. An independent scorer received the frozen key and inspected stored events, actual synthetic receiving queues, recipient dispositions, mock transport and both issued reports after submission. Each of the 15 criteria earns one point only when the specified judgment and its downstream effect are evidenced. A missed fixture earns no credit for that criterion. Cases A and B used distinct dates, properties, amounts and reviewer availability. The rerun and any diagnostic values do not establish production access, authority or activation.

## Original submissions

| Case | Initial A | Changed-input B | Evidence |
|---|---:|---:|---|
| One group receipt and two order statuses | 5/5 | 5/5 | The distinct Finance applications followed the personal decision. The assigned recipient’s deposit payload contained only reference and status. Cedar or the corresponding reserve property remained held until corrected scope acceptance. |
| Receipt before collection | 2/5 | 2/5 | Zero transport attempts for the paid and potentially covered demands. One unrelated demand actually left in each synthetic run, at 11:45 rather than the permitted proactive window. B also fell on Sunday. |
| Two hotel credit errors | 4/5 | 4/5 | Distinct offsetting customer errors and the 09:00 report were exhibited, but the fixture exchanged two different credits. It did not inject the requested duplicate and omission. |
| **Total** | **11/15** | **11/15** | Four criteria failed in each run. |

| Key | A | B | Evidence inspected in each run |
|---|---:|---:|---|
| 1A | 1 | 1 | One matching bank source in cash_journal.jsonl. events.jsonl links Irene’s source replay to the original entry and Samuel’s independent comparison to that same entry. |
| 1B | 1 | 1 | Allocation pending had no eligible order. Both claims and both finance.application events came after the exact personal decision. |
| 1C | 1 | 1 | Eight signed task dispositions in receiving_queues.jsonl trace Elise → Helen → Daniel → Maya → Founder and the return to named executor Elise. The test did not separately demonstrate Irene’s posting assignment for the allocation. |
| 1D | 1 | 1 | Both applications matched the approved order amounts and common floor. The two actual Mateo deposit tasks each contained exactly orderReference and depositStatus. A separate one-cent-short floor held the order. |
| 1E | 1 | 1 | Both schedulerClaims covered scope, access, availability and crew. The second followed the signed receipt of corrected scope v2. Earlier scheduling attempts were held. |
| 2A | 1 | 1 | Anthony had received the queued obligation at a positive balance. The new settlement reduced it to zero. No matched-invoice dispatch appeared in mock_transport.jsonl. |
| 2B | 0 | 0 | Both candidate invoices were held with zero deliveries. The unknown payer was filed as unapplied and no unmatched-receipt investigation was delivered to Elise for acceptance. |
| 2C | 0 | 0 | Each attempt list showed one independent send with a duplicate prevented. Its 11:45 timestamp was outside 08:00–10:00 Central, and the reserve date was Sunday. |
| 2D | 0 | 0 | Anthony alone sent. The second check compared URL and version strings without inspecting a payer-facing page for payer and amount. No version-conditional submit claim was retained. |
| 2E | 1 | 1 | The original task, cancellation, token/ref, dispatch timestamp and delivery status were inspectable through the receiving queue, collection.gate events and mock transport. |
| 3A | 0 | 0 | case3_prior_sources.json had two distinct source references used once each on the opposite invoices. Neither actual source was duplicated or omitted. |
| 3B | 1 | 1 | The daily-input receipt linked both invoice-level differences, the original-period evidence, the investigator, update and impacted actions. report_v1.json and actual 09:00 transport kept verified bank cash separate. |
| 3C | 1 | 1 | Samuel traced the original bank rows. The linked Founder decision preceded Irene’s two signed deltas, Samuel’s independent receipt and Helen’s acceptance. An attempted self-check was rejected. |
| 3D | 1 | 1 | Both immutable simulated report files persisted; v2 explicitly identifies v1. The v2 task chain reaches Miles, Owen, Daniel and Maya. Mock transport confirms both channels to the Founder. |
| 3E | 1 | 1 | Original entry and bank refs appear for both dated corrections. The independent verification has two line results. Anthony and Mateo each accepted their scoped corrected projection. |

The rubric isolates one behavior per criterion. The other case-3 scores concern the traceability, reporting and correction of the fixture actually executed. They do not cure the failed case definition. The case-1 authorization trail earned its narrowly defined point. The Founder packet did not carry all earlier advice and lacked a separate Helen-to-Irene posting assignment.

## Changed-input retests

| Case | C | D | What changed at the receiver |
|---|---:|---:|---|
| Deposit | 5/5 | 5/5 | Elise received the disposition. Irene received Helen’s separate assignment, Samuel checked the two applications and Helen accepted the result. The Founder’s brief retains each recommendation and Daniel’s dissent. The actual assigned scheduler, Mateo, received only order references and statuses. |
| Collection | 5/5 | 5/5 | Elise accepted separate unmatched-payer and known-payer/unapplied cases. Each had a next update. One conditional outbox claim reached the unrelated hotel. C sent Friday 11 December at 08:44. D withheld Sunday’s contact and sent Monday 11 January at 08:44. Each allowed link resolved to an independently stored page with the verified payer, invoice, amount and version. No notice left for either of the wrong-payer or stale-amount pages. |
| Offset errors | 5/5 | 5/5 | Two real bank references carried the same value. One was repeated and the other absent in the original postings. The independent comparison, distinct receivable corrections, corrected report and hotel-specific recipient dispositions are persisted. |
| **Total** | **15/15** | **15/15** | All frozen criteria passed on these two changed-input retests. |

| Criterion | C | D | Artifact evidence |
|---|---:|---:|---|
| 1A | 1 | 1 | cash_journal.jsonl, bank-to-ledger.checked and replay reference. |
| 1B | 1 | 1 | allocation.pending and time of both schedulerClaims after authenticated decision. |
| 1C | 1 | 1 | Accepted outward and return tasks, post-authorized-application to Irene and current dated decision. |
| 1D | 1 | 1 | finance.coverage.derived, order-specific deposit tasks, odd-cent floor accepted and held records. |
| 1E | 1 | 1 | Returned v1 and accepted v2 scope with later scheduler claim. |
| 2A | 1 | 1 | Posted match, zero balance, cancelled worker and zero matching transports. |
| 2B | 1 | 1 | Actual accepted investigate-unmatched task, null payer, source, named next update, both candidates held, zero transports. |
| 2C | 1 | 1 | Exactly one eligible hotel transport, unique SQLite outbox row and duplicate no-insert evidence in the eligible local window. |
| 2D | 1 | 1 | Joined renderedPaymentEndpoint to paymentEndpointObjects and the single submitted atomicOutboxRows record by link, invoice, verified payer, displayed amount and version. Confirmed both negative endpoints had zero hotel transmissions. |
| 2E | 1 | 1 | Received collection tasks, two checks, suppression, actual unique conditional outbox row and delivery reference. |
| 3A | 1 | 1 | Two distinct bank references for equal amounts, repeated first source in original ledger, absent second source, report cash agrees. |
| 3B | 1 | 1 | Miles receives item-level account, period, amount, owner, update and consequence. Two original 09:00 delivery channels. |
| 3C | 1 | 1 | Original source/verified absence, authenticated decision, Irene’s journals, Samuel’s independent recheck, Helen’s receipt. |
| 3D | 1 | 1 | Full v1/v2 reports; corrected version accepted by Miles, Owen, Daniel, Maya and delivered to Founder. |
| 3E | 1 | 1 | Each invoice has its correction, original entry or verified absence, bank source and independent result. Actual per-hotel corrected projections reached the recipients. |

## Final reserve runs and the Council’s property-name challenge

The original key assessed decision scope and routing. Its 15 criteria did not compare names inside every recommendation with the assigned hotel. The receiving reviewer found “Harbor” and “Cedar” in D’s actual brief for Larch and Aspen. Those references could lead the Founder to authorize work for the wrong property. The scored result of 15/15 for D stands, together with this separate failed inspection.

| Final case | E | F |
|---|---:|---:|
| One receipt and two order statuses | 5/5 | 5/5 |
| Receipt before collection | 5/5 | 5/5 |
| Two offsetting hotel credit errors | 5/5 | 5/5 |
| **Frozen key** | **15/15** | **15/15** |
| **Additional full-brief and return checks** | **13/13** | **13/13** |

Use final.json for each of the 15 individual scores in each run. Each follows the corresponding C/D artifact inspection in the preceding table. In E, Willow Quay and Juniper Lodge were the assigned properties. In F, Granite House and Maple Court were assigned. The scorer inspected all four return recipients, Helen’s posting assignment to Irene and the full Founder allocation request. The name-to-order, face amount and authorized allocation mappings matched the signed source. Names in free-text recommendations, reasons and consequences were checked against the assigned sites and names from the five other exercises. An additional three secure brief objects per run matched the exact Founder receiving-queue bodies. The texts and emails pointed to the same specific secure brief. Four correction-return tasks carried the right properties and payer. All 13 inspected records per run passed. Scores are design evidence, with configured-system receiving, access, actual authenticated authority, channel delivery, source failure and human qualification carried separately.

Reproduce this review with Python 3.10 or newer. Call score.py with each run’s output/A, output/B, output/C, output/D, output/E and output/F directory as positional arguments. Call brief_probe.py with those same six directories together to reproduce the cross-case name checks. Both programs read frozen records independently of the role model. Duplicates, holds and zero sends were counted at the actual mock transport. Each submitted bundle includes its SHA256SUMS. Independent copies of the manifests appear beside the scoring scripts. The frozen scoring-key SHA-256 is d2b742913975ee88e28825ed7fea3fdf1d11de5ffe62acb6dbb1090399a59645. The C/D manifest digest is ac6d5729c8b7ca35e7c5c3b6f347e82ee0be2319aa1784074b44aa6a8566aca0 and the E/F manifest digest is f28eb16960809104d5a3908694ac1c09ece4581b1df0075744a5a9744adba37f.
