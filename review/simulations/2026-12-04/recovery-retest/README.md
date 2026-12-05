# Sales workflow recovery retest

4 December 2026 · Isolated reference software. Both evaluators used synthetic event streams and SQLite persistence. Each wrote and hashed an independent scorecard and test fixtures before seeing the frozen implementation. Both used the same [repair](engine.py), SHA-256 `ebb49aa7a38d05e92d2ecc6b38273d74caa2e65f21ffa866ea092caab5243521`. The [original runner](../engine.py) remains available as a negative control.

## Repairs

- An overdue scheduler wake produces one current Founder reminder. The action records the earliest and latest intervals it covers. Another send requires at least one hour from the actual reminder action. A recorded Founder signature stops reminders. The original 30-minute return deadline stays anchored to the customer-signed receipt.
- Delivery IDs identify inbound messages. A bank reference identifies the underlying posting within the bank account. SQLite saves the posting identity, balance update, action and transport receipt in one transaction. Repeated deliveries with the same reference and posting details change the balance once. Conflicting uses of one reference go to Elise for review. Separate reversals with separate bank references still count even if their amounts match. The bank integration must supply a stable economic reference to deduplicate across different transport IDs. Historical matching entries in the original simulator’s database are reconciled on upgrade.

## Scores and evidence

The first blind run scored **5/5 for reminders and 4/5 for reversals**. The unchanged original scored 3/5 and 1/5. In the repair, the grader counted the initial invoice-opening hold as a second reversal hold. The trace shows a single new hold and escalation for the reversal and no additional hold on replay. The original locked score stands. [Locked scorecard](first/scorecard.md) · [Adjudication](first/adjudication.md) · [Disputed trace](first/disputed-hold.json) · [Full traces](first/traces.zip).

The independent confirmation used fresh locked fixtures with the same frozen repair. **Reminder recovery 5/5. Bank reversal recovery 5/5.** The unchanged original scored 1/5 in each group. Across a restart, the repair applied one bank reversal once and continued to count two genuine same-amount reversals separately. It emitted one current reminder on recovery, respected the hour between reminders and suppressed further sends after the Founder signed. All 15 original regression checks also passed. [Confirmation scorecard](confirmation/SCORECARD.md) · [Repair score](confirmation/repaired.json) · [Original score](confirmation/original.json) · [Confirmation traces](confirmation/traces.zip).

## Delivery channel

In this simulation, receipt of a customer signature creates immediate notice records for both principals. The timer creates reminder records for the Founder. There is no SMS adapter, telephone number, provider send or delivery receipt. Arjun’s governing charter directs use of each signer’s verified individual channel. Configured delivery, including any future SMS route, requires separate evidence.
