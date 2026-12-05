# First-attempt blind evaluation

| Run | Founder reminder | Deposit reversal | Combined |
|---|---:|---:|---:|
| Frozen repair, locked scoring | 5/5 | 4/5 | 9/10 |
| Unchanged original, locked scoring | 3/5 | 1/5 | 4/10 |

The original emitted three simultaneous reminders on the first 217-minute wake. The repair emitted one at the actual wake and its next one at minute 277. The original posted a $315 reversal twice under two delivery IDs. The repair kept the shortfall at $315. Two distinct $275 reversals still produced a $550 shortfall.

## Adjudication, separate from the locked score

The repair failed the d2 assertion on lifetime action counts. Its trace contains an invoice-opening hold at 07:42:20, then one new hold and one commitment escalation when funding falls at 07:46:20. Replay of the original event and a separate delivery ID across restarts add no actions, and the shortfall remains $160. The assertion counts the invoice-opening hold as a second post-booking hold. This is a test defect. The observed trace meets the intended d2 requirement. The locked test and 9/10 result have been preserved. A trace-based reading of the published criteria gives 10/10 for the repair and 4/10 for the original. These checks apply only to the specified synthetic cases.

From this directory run: sh commands.sh. Inputs, restarts and snapshots are in repair-run and original-run. Recorded digests of the frozen submission and negative control are in engines.sha256.
