# FIN-004 receiving tests · 6 December 2026

The [current collections simulator](current/README.md) implements the Founder’s December 9 ruling. The earlier December 6 runner is retained for reproducing its dated results.

**Activation recommendation: hold.** On the first submission for each of 33 fresh synthetic cases, 24 passed, six produced a result contrary to the expected control, and three lacked required receiving evidence. All effects were confined to local models. A model result establishes neither a production defect nor a receiving supervisor’s acceptance.

| Receiving area | Passed | Failed | Evidence missing | Total |
|---|---:|---:|---:|---:|
| Finance | 6 | 2 | 2 | 10 |
| Sales | 10 | 3 | 0 | 13 |
| Operations | 7 | 1 | 1 | 9 |
| Shared Finance → Operations and Sales case | 1 | 0 | 0 | 1 |

## What was exercised

The first packet contained 27 cases (20 passed, five failed, two unverified). Six additional cases drawn from the standing receiving issue ran blind against the same unchanged models (four passed, one failed, one unverified). One point per case required every observation to match. Across the cases, 108 of 121 individual checks passed, ten contradicted the expected result and three observations were unavailable. A successful case establishes only the specific assertions in its key.

In the shared case, a $1,250 receipt against a $2,500 invoice changed both downstream decisions. Only the order with the Founder’s exact $800 allocation became eligible. The second order stayed held. The stale $2,500 demand was suppressed, and the refreshed $1,250 demand reached the simulated provider once. Operations eligibility was observable; an actual booking was outside this model.

Other passes included an independent order proceeding during a group hold, return of an incomplete fulfillment packet while billing continued, rejection of a superseded funded receipt after a reversal, preservation of a sunk travel cost, payment just before a notice, and reconciliation of an accepted submission whose response was lost. Explicit false sender, timing, link, feed and authority facts all held the affected Sales action. The negative tests below show what happens with *missing* facts or a second queue identity.

## Findings requiring verification

| Cases | Expected and observed | Who needs to verify the correction |
|---|---|---|
| F04 | A customer reported a $2,500 payment; bank verification and authorized application followed under the same reference. The model treated verification as a duplicate, recorded zero verified receipts and left $2,500 open. The notice stayed on hold. | Elise and Irene trace the report through verification and authorized application. Samuel reconciles the single posting and Helen checks the zero balance. |
| F05 | Two source accounts used the same external reference for $525 and $725. Only $525 posted. The model showed $1,975 collectible; the correct balance was $1,250. | Irene and Samuel verify source-account-plus-reference identity, conflict handling and deduplication on the accounting connector. |
| S04 and S13 | Two queue IDs for the same initial notice produced two simulated submissions. A separate case produced a second initial notice after a dispute cleared. Each case permitted one submission. A retry on the *same* queue ID did suppress correctly. | Anthony, the assigned Sales sender and Technology verify one claim per obligation, purpose and authorized attempt, including after dispute resolution, restart and concurrent queue delivery. |
| S10 | The simulated sender submitted once when explicit evidence for authority, feed freshness, contact window and payer-link verification was omitted. | Anthony and the sending supervisor verify that absence of required evidence holds dispatch. Audrey confirms a group-account assignment and Felix records an accepted transfer when applicable. |
| O06 | With enough funds and a valid allocation, an explicit stale-feed flag still produced order eligibility. The local model did not create a booking. | Mateo and Technology demonstrate the hold immediately before Aaron’s scheduling claim and prove that independent work can proceed. |
| F08 and F10 | A pending receipt named Elise without recording a next-update time. Across the Central cutoff the $625 disputed line persisted numerically, but the receiving output did not demonstrate its original dispute timestamp. | Helen checks the actual pending task and due/actual response times. Miles compares both dated reports and the original dispute event. The 12-hour rule governs the internal disposition that names the decision owner and next update. F08’s examiner used a within-12-hours example for the next update; that example sets no new policy deadline. |
| O07 | Replaying a funded order yielded two eligibility decisions. The model exposed no Aaron scheduling claim or assignment count. Neither a single nor a duplicate booking was observed. | Mateo and Aaron trace one current order to one durable scheduling assignment. Beatrice checks field dispatch or actual provider status if already dispatched. |

## Before activation

1. **Technology and the receiving teams** run the specimens with synthetic identities on the configured accounting, Sales, scheduling and provider-test endpoints. Capture the source’s last successful update, both versioned checks on the same task, conditional claim and external outcome. Include a delayed feed, duplicate jobs, a crash or timeout after provider acceptance, a late reversal after travel commitment and a changed order or invoice during release. Inspect what the payer can actually open and what Aaron and Beatrice actually receive.
2. **Daniel Park** accepts or returns the exact Finance procedure with Elena Brooks independently doing so for Operations and Simone Carter for Sales. Record the task and version, due and actual time, expected and observed result, evidence, disposition, correction owner and next update. A synthetic pass does not supply their signatures or receipts.
3. **Supervisors** establish qualification and named access for the specific performers. Verify that the sender sees only the assigned account and the recipient sees only the correct invoice or order. Record access verification, supervisor acceptance, authorized technical release and live activation separately. Grace closes implementation on accepted evidence and Arthur links closure to FIN-004.
4. Retain all first returns, correct the demonstrated failure modes in the applicable implementation and blindly retest with new amounts, identities and event orderings. The original grading stands. Broader department tests tracked in issue 7 retain their own status.

## Basis and reproducibility

[FIN-004 v0.01 §§2–7, approved 6 December 2026](https://github.com/SiteSeeAI/SiteSee-Corporate-Policy/blob/0e0d94058418012db15d616c7495800b22115a77/SiteSee_FIN-004_Customer_Ledger_Checks_v0.01.docx) · [Receiving owners and handoffs](https://github.com/SiteSeeAI/Employee-Charters/blob/f9e5cbaa54df7c0499c98c4543197c53e372c470/review/FIN-004-receiving-owners.md) · [Sales v0.13 §§2A and 11](https://github.com/SiteSeeAI/Employee-Charters/blob/sales/review/00_Sales_Charter_v0.13.md) · [Operations v0.02, signed agreement and deposit confirmation](https://github.com/SiteSeeAI/Employee-Charters/blob/operations/review/00_Operations_Charter_v0.02.md) · [Standing receiving issue #7](https://github.com/SiteSeeAI/Employee-Charters/issues/7).

The executable subjects were the filed Elise billing, Hannah cash-posting, FIN-004 reminder and SQLite release simulations from [Finance commit f9e5cba](https://github.com/SiteSeeAI/Employee-Charters/tree/f9e5cbaa54df7c0499c98c4543197c53e372c470/review/simulations). Their source blobs were verified before testing. They model separate parts of the workflow. The exercise adapter drives their public methods and records responses. Payer views, assignment receipts and provider acceptance are represented by fixtures or test doubles wherever modeled. No configured test tenant or named supervisor session was available for this run.

The exercise runner was frozen before the first specimens. For each packet, the synthetic events, expected results and grader were fingerprinted before execution. The answer key was removed from the filesystem during execution. Only the input packet was passed to the runner. The first return was fingerprinted before restoring the key and grading. This was a blind software exercise; no human or separate employee operator participated.

From the directory containing this README, use Python 3.10 or newer. The case list and assertion-by-assertion results are in [the first scorecard](receiving/results/score.json) and [the supplemental scorecard](receiving/supplement/score.json).

```sh
sha256sum -c receiving/results/pre-run.sha256
sha256sum -c receiving/results/first-return.sha256
sha256sum -c receiving/supplement/pre-run.sha256
sha256sum -c receiving/supplement/first-return.sha256
python -I -B receiving/runner/exercise.py < receiving/exam/specimens.json | cmp - receiving/results/first-return.json
python -I -B receiving/exam/score.py receiving/exam/key.json receiving/results/first-return.json | cmp - receiving/results/score.json
python -I -B receiving/runner/exercise.py < receiving/supplement/specimens.json | cmp - receiving/supplement/first-return.json
python -I -B receiving/exam/score.py receiving/supplement/key.json receiving/supplement/first-return.json | cmp - receiving/supplement/score.json
```

## Corrected receiving simulation

[Current model and scored retest](retest/README.md). The six failures and three evidence gaps passed on regression. All 33 original cases and all 11 fresh blind cases passed. Activation remains on hold pending configured endpoint verification and receiving-owner acceptance.
