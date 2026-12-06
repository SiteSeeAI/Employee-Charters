# F07 Lydia Tran · Second Council software simulation

**6 December 2026. All three Council findings reproduced on v0.00. The corrected v0.01 passed six of six prespecified scoring criteria.** The three findings are closed for the simulated workflow. The Founder agreed to the corrections and the simulation. At the close of scoring the role design was Pending Founder Approval. The Operating Founder subsequently approved v0.01 for role design on 6 December 2026.

| Criterion | Result observed by the scorer |
|---|---|
| Advice at the Founder | Both channels received the exact version/link for the revised vendor and refund decisions. Each carried David’s, Owen’s, Daniel’s and Maya’s advice, including attributable dissent or a named pending view and its subsequent append. |
| Return and assignment | The authenticated disposition passed from the Founder to Maya, Daniel, Owen and David, with a distinct receipt at each hop. Owen separately assigned the exact version to Lydia. Decline or deferral yielded zero submissions. |
| Original deadline notice | The simulated processor received TR598 at 15:19 Central. At the 16:10 cutoff the Founder received an on-time initiation, unknown effect, $1,865 exposure, both destinations held and Owen’s next update at 16:30. |
| Independent timing and effect | Three fresh $2,475 cases reported on-time, late and unverified initiation while effect remained unknown. Each preserved the original 24 elapsed hours across the autumn clock change. Miles received the dated prior-day reporting input for 09:00 Central. |
| Source evidence received | Lydia → Owen → David carried original payment, source account, unique reversal ID, amount, currency, posted time and evidence. Missing IDs and conflicting reuse produced a return and zero submissions. |
| Refund amount and replay | The original refund was corrected to $790. In the fresh case two distinct $360 reversals and one replay affected the balance by $720. After earlier returns, retention and other claims, the $1,450 request stopped and the separately authorized replacement was $1,140. |

**Scope.** Seventeen tracks, including the original advance regression, original and fresh changed-bank and refund cases, unknown outcomes, malformed evidence and negative authority cases. There were 339 recipient-read deliveries. The independent runner knew the required controls. The six scoring criteria were frozen separately before the scorer saw the results. Initial approvals, accounts, credentials, gateways and bank records were synthetic. Named permissions, live release and recovery, qualification and supervisor acceptance remain open.

## Evidence and reproduction

- [Frozen rubric](rubric.md), [scored return](score.json) and [independent scorer](score.py).
- [Unchanged baseline findings](baseline-findings.json) and [baseline inspection](inspect_baseline.py). The historical [15/15 retest](../retest/retest.json) replayed byte for byte before the new three checks were applied.
- [Runner notes and receipt IDs](exercise/README.md), [fresh inputs](exercise/inputs.json), [tested narrative](exercise/tested.md) and [runner](exercise/runner.py).
- [Track summaries](exercise/run/summary.json) and [sealed evidence archive](exercise/receiving-evidence.zip). Extract the ZIP inside exercise/ to recover run/results.json, all delivered envelopes, receiver decisions, processor and bank fixtures, and both recipients’ refund calculations.
- From exercise/ run `python3 runner.py --output replay`. Compare replay/results.json and replay/summary.json with the extracted originals. From the parent directory run `python3 score.py exercise/replay/inboxes`. Both files reproduced byte for byte. The scorer returned 6/6 on both sets of receipts.

The frozen rubric has SHA-256 6155123f3ea31794a219b6dcd7fafecf4060b7694a0a2c0b04ab1802f7dfefbc. The sealed result has SHA-256 9dce1a45adb29b3693ac19a72d816b25881396a756720406b9b79a331fbcad1b.
