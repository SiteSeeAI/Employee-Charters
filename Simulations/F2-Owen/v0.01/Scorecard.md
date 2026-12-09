# Owen T. Fischer · Reservation release · Independent blind retest

9 December 2026. Two blind decks passed **95/95 each**, for **190/190 checks across 20 executed cases**. The decks exercise the same ten designs with independently varied amounts, dates and stable references. No corrected-run failures occurred. The result supports the corrected role design. Named access, configured bank and processor evidence, concurrent delivery, receiving-team acceptance and activation remain open in Finance issue 7.

## What was graded

| Case design | First deck | Second deck | Required evidence |
|---|---:|---:|---|
| Delayed original-attempt corroboration | 12/12 | 12/12 | Both destinations held, Founder clock preserved, release follows Samuel’s check. |
| Another attempt named by independent evidence | 5/5 | 5/5 | The original stays reserved and the changed destination cannot receive a submission. |
| Another currency on independent evidence | 5/5 | 5/5 | The original reservation holds when the corroborating currency differs. |
| Confirmed partial effect with remainder still open | 5/5 | 5/5 | An unresolved remainder cannot be released or resubmitted. The Founder receives the exposure. |
| Terminal partial provider payment with replay | 14/14 | 14/14 | Cumulative effects produce only incremental posts. Owen releases unused funds once. Residual exposure carries the original deadline. |
| Terminal partial refund with replay | 14/14 | 14/14 | The original claim and reimbursable entitlement differ. David revalidates the smaller net remainder. |
| David attempts to release the reservation | 10/10 | 10/10 | The attempt fails. Only Owen subsequently releases the corroborated unused amount. |
| Original refund reservation exceeds entitlement | 10/10 | 10/10 | A proposed refund for the released amount fails. Only the supported available amount can proceed. |
| Full provider payment already proved | 6/6 | 6/6 | The original closes with zero unused funds released and no replacement. |
| Separate fresh approval, assignment and acceptance | 14/14 | 14/14 | No execution without exact authority and separately accepted assignment. Wrong-version and duplicate submissions fail. |
| **Total** | **95/95** | **95/95** | **190/190** |

## What the recipients actually received

In the second delayed-provider case, Lydia’s processor submissions to each bank were held at receipts 3 and 4. The Founder received the original deadline at receipt 7. Samuel delivered independent evidence to Owen at 8. Owen released $88.77 at 9. The Founder’s disposition, Owen’s separate assignment, Lydia’s acceptance and the single replacement submission appear at 18, 22, 23 and 24.

In the second partial-refund case, Irene posted $21.46 cumulatively against the original attempt. At receipt 9 Owen released $114.82 of unused reservation. The Founder received the still-open $98.39 customer exposure, original deadline and named next update at receipt 15. Replayed processor and independent confirmations and release added zero effects (16–18). David validated the net $98.39. The Founder’s new decision was returned to David. Only after Owen’s separate assignment at 28 and Lydia’s acceptance at 29 did the processor receive one $98.39 instruction at 30. The simulation ends with settlement pending.

## Baseline and method

The original May trace was inspected separately. Its processor result at event 194 precedes the replacement submission at 231, with no intervening Samuel receipt. Event 238 concerns the replacement. This is a static finding in the previously scored baseline. The previous grading covered its published criteria. No retrospective numerical score has been assigned to that baseline.

The independent grader sealed the rubric and decks before inspecting the runner or any output. The runner author received the interface and governing requirements only. The grader then executed one standalone Python process for every case prefix and inspected receiving records, actor, version, amount, reservation state and absence of an accepted processor submission where required. Each complete case trace and scored prefix is filed. The second deck ran against the same unchanged runner. Two unused reserve decks are included solely to reproduce the seal. Their contents are now disclosed and unsuitable for future blind qualification.

The test uses synthetic accounts, fixed role identities and in-memory queues. Fresh processor evidence, independent source ownership, authenticated decisions and atomic concurrent release require separate configured-endpoint verification. The simulation assumes the underlying current entitlement as an input. It does not connect to customer, bank, or provider systems.

**Authority.** David Okafor v0.02 §5 and Case 3. Lydia Tran v0.01 §5 and Case 2. Finance Department Charter v0.05, “Return and execution” and Cases 2–3. The independent reviewer’s findings are design evidence. The Operating Founder decides role approval and live activation separately.

## Reproduce

Unzip the evidence bundle. From the extracted grader directory run the following commands with Python 3. The scorer requires a new output folder on each invocation.

```sh
python score.py frozen/initial-runner.py initial-deck.json check-first
python score.py frozen/initial-runner.py successor-deck.json check-second
```

Frozen runner SHA-256: `24d83a4037315f91d9c282fcb7010824d8620f1b908e56b6681950675b72a697`. Sealed rubric/deck manifest SHA-256: `7d717045972f25b125fe9e588c7b5777c1b0ad0a1910a872c2692343e9b07cf6`. The evidence inventory records the SHA-256 of each filed member.
