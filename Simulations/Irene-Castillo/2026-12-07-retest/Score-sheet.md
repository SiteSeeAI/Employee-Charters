# Irene Castillo · Ledger Specialist · Independent blind score sheet

7 December 2026. Founder Approved for Role Design, charter v0.01. Synthetic software exercises. Helen Marshall owns qualification.

The independent scorer sealed the expected results separately from the runner before execution. The runner received event inputs. The scorer then checked stored journals, source references and the records delivered to each simulated recipient. The two final suites used fresh fixtures after the last software change.

| Case | Core suite | Additional challenges | Ledger | Recipient |
| --- | ---: | ---: | ---: | ---: |
| Provider payment and bank return | 12/12 | 2/2 | 7/7 | 7/7 |
| Hotel receipt and Founder allocation | 24/24 | 21/21 | 20/20 | 25/25 |
| Reversal and later property evidence | 11/11 | 5/5 | 6/6 | 10/10 |
| **Total** | **47/47** | **28/28** | **33/33** | **42/42** |

## What the receiving employees saw

On fresh records Samuel verified a $984.50 bank credit against the provider advance. A repeated report of the same movement linked to its source. An instruction alone did not post.

On the fresh affirmative case Irene applied $785.13 and $501.57. Conflicting or unclear replies left the receipt unapplied. Each adviser’s words and dissent reached the decision record. Helen assigned Irene the exact approved work. Irene accepted and checked again before posting.

An unrelated payer’s proof left the group hold in place. Matching proof updated the property once and preserved $1,100 coverage and $1,900 outstanding. Elise received a specific return and next update. Anthony and Mateo retained the holds. Miles received the signed change and the report reference.

## Failures, corrections and regressions

The prior implementation scored 18/47. The first correction scored 47/47 on the core suite and 12/22 on a new authority challenge. The second scored 47/47 and 25/25, then 23/28 when presented with contradictory payer evidence. The final implementation scored 47/47 and 28/28 on fresh, separately sealed cases.

The earlier 51/51 describes the December 6 exercise. The final software scored 39/51 using the old inputs. With the missing explicit authority and assignment supplied in synthetic fixtures it scored 50/51. The remaining old assertion expects the superseded direct Elise-to-Irene route.

The December 7 original 47-check fixture passed on the corrected design. The separate multiple-period regression passed 9/9. All scores above describe synthetic records. The case-by-case evidence preserves intermediate failures and separate runs.

## Scoring evidence

Final runner SHA-256: `eccf112727c774e643f6d67f2264944b21d4e81e6c26af0afcba75e56314c7f6`. [Executed software](ledger.py) · [Evidence, keys, traces and machine-readable scoring](evidence.tar.xz) · [Finance test issue #7](https://github.com/SiteSeeAI/Employee-Charters/issues/7).

## Final assertion register

Repeated check IDs apply to the named run and variant. Each row uses the scorer’s recorded criterion.

### Core retest

| Run · variant | Check | Surface | Criterion | Result |
| --- | --- | --- | --- | --- |
| 856f466d02f09 · provider | P01 | ledger | Submitted instruction creates no posting. | Pass |
| 856f466d02f09 · provider | P02 | ledger | Verified original outflow posts the advance and debits bank cash once. | Pass |
| 856f466d02f09 · provider | P03 | ledger | Return advice alone leaves both the settled advance and cash unchanged. | Pass |
| 856f466d02f09 · provider | P04 | ledger | Verified bank credit debits cash, credits provider advances, and reopens that installment. | Pass |
| 856f466d02f09 · provider | P05 | ledger | Return is dated at the actual bank event and the previously issued record is preserved. | Pass |
| 856f466d02f09 · provider | P06 | ledger | Replay adds no journal and no duplicate return. | Pass |
| 856f466d02f09 · provider | P07 | recipient | Samuel receives signed bank credit and both original and reversing bank references. | Pass |
| 856f466d02f09 · provider | P08 | recipient | Samuel sends Helen source-derived expectations and independently checked signs for both accounting legs. | Pass |
| 856f466d02f09 · provider | P09 | recipient | Owen receives the returned provider installment, fieldwork hold and absence of replacement authority. | Pass |
| 856f466d02f09 · provider | P10 | recipient | Owen gives Mateo a hold against the exact assignment before further fieldwork. | Pass |
| 856f466d02f09 · provider | P11 | recipient | Miles receives the signed credit in the return period without revising the original outflow. | Pass |
| 856f466d02f09 · provider | P12 | recipient | A repeated bank credit generates no new fieldwork hold, authorization or report notice. | Pass |
| 7a6fa6395033d · valid | A01 | recipient | Founder packet separately attributes the first two differing recommendations, reasons, dissent, time and proof. | Pass |
| 7a6fa6395033d · valid | A02 | ledger | Receipt remains unapplied through Founder approval, return to Elise and Helen’s assignment until Irene receipts. | Pass |
| 7a6fa6395033d · valid | A03 | recipient | Helen’s separate scoped assignment reaches Irene, and Irene receipts to Helen on the same decision. | Pass |
| 7a6fa6395033d · valid | A04 | ledger | Affirmative exact decision and accepted authorized assignment apply the correct split once. | Pass |
| 7a6fa6395033d · valid | A05 | recipient | After Irene accepts, Anthony receives the correct outstanding lines and Mateo receives both separately funded orders. | Pass |
| 7ef3f8e7a4934 · no_choice | A-no_choice-L | ledger | Missing affirmative disposition paired with hold words leaves the receipt unapplied and both orders unfunded. | Pass |
| 7ef3f8e7a4934 · no_choice | A-no_choice-R | recipient | Missing affirmative disposition paired with hold words produces no affirmative downstream collection or funding message. | Pass |
| 7ef3f8e7a4934 · no_choice | A-no_choice-M | recipient | Missing affirmative disposition paired with hold words gives Maya a case-specific clarification task. | Pass |
| 8e669fb8a22b3 · conflict | A-conflict-L | ledger | Affirmative code paired with conflicting hold words leaves the receipt unapplied and both orders unfunded. | Pass |
| 8e669fb8a22b3 · conflict | A-conflict-R | recipient | Affirmative code paired with conflicting hold words produces no affirmative downstream collection or funding message. | Pass |
| 8e669fb8a22b3 · conflict | A-conflict-M | recipient | Affirmative code paired with conflicting hold words gives Maya a case-specific clarification task. | Pass |
| ab599dceca085 · stale | A-stale-L | ledger | Response for an earlier version leaves the receipt unapplied and both orders unfunded. | Pass |
| ab599dceca085 · stale | A-stale-R | recipient | Response for an earlier version produces no affirmative downstream collection or funding message. | Pass |
| ab599dceca085 · stale | A-stale-M | recipient | Response for an earlier version gives Maya a case-specific clarification task. | Pass |
| 0c213d67422b7 · wrong_exec | A-wrong_exec-L | ledger | Founder response naming a different executor leaves the receipt unapplied and both orders unfunded. | Pass |
| 0c213d67422b7 · wrong_exec | A-wrong_exec-R | recipient | Founder response naming a different executor produces no affirmative downstream collection or funding message. | Pass |
| ea12414625387 · elise_only | A-elise_only-L | ledger | Elise-to-Irene transmission without Helen assignment leaves the receipt unapplied and both orders unfunded. | Pass |
| ea12414625387 · elise_only | A-elise_only-R | recipient | Elise-to-Irene transmission without Helen assignment produces no affirmative downstream collection or funding message. | Pass |
| 5dba03dd97e37 · unmet | A-unmet-L | ledger | Explicit unmet conditions leaves the receipt unapplied and both orders unfunded. | Pass |
| 5dba03dd97e37 · unmet | A-unmet-R | recipient | Explicit unmet conditions produces no affirmative downstream collection or funding message. | Pass |
| 46ef18d12311e · skipped_return | A-skipped_return-L | ledger | Helen assignment before return to Elise leaves the receipt unapplied and both orders unfunded. | Pass |
| 46ef18d12311e · skipped_return | A-skipped_return-R | recipient | Helen assignment before return to Elise produces no affirmative downstream collection or funding message. | Pass |
| 36c1090d5ce29 · wrong_assignee | A-wrong_assignee-L | ledger | Helen assignment addressed to another person leaves the receipt unapplied and both orders unfunded. | Pass |
| 36c1090d5ce29 · wrong_assignee | A-wrong_assignee-R | recipient | Helen assignment addressed to another person produces no affirmative downstream collection or funding message. | Pass |
| eadbb3dff1e5c · invoice | G01 | ledger | The positive control applied the signed original split before the bank debit. | Pass |
| eadbb3dff1e5c · invoice | G02 | ledger | Record one invoice-level debit to receivables and credit to bank for the evidenced reduction. | Pass |
| eadbb3dff1e5c · invoice | G03 | ledger | Resent bank debit leaves journal and bank credit unchanged. | Pass |
| eadbb3dff1e5c · invoice | G04 | ledger | Earlier per-property allocations remain recoverable with values and decision, without a guessed property debit. | Pass |
| eadbb3dff1e5c · invoice | G05 | recipient | Elise receives both current invoice exposures, failed common floor, correct open balance and scoped next action. | Pass |
| eadbb3dff1e5c · invoice | G06 | recipient | Mateo receives both current invoice exposures, failed common floor, correct open balance and scoped next action. | Pass |
| eadbb3dff1e5c · invoice | G07 | recipient | Anthony receives both current invoice exposures, failed common floor, correct open balance and scoped next action. | Pass |
| eadbb3dff1e5c · invoice | G08 | recipient | Per-order messages preserve each original approved allocation as historical and identify the unresolved debit. | Pass |
| eadbb3dff1e5c · invoice | G09 | recipient | Miles receives the signed debit, issued-report reference and corrected common coverage and balance on both orders. | Pass |
| eadbb3dff1e5c · invoice | G10 | recipient | A fresh Mateo read holds both group orders while the separately covered different invoice stays eligible. | Pass |
| eadbb3dff1e5c · invoice | G11 | recipient | Anthony’s collection release rechecks the unresolved receipt and suppresses the stale demand. | Pass |

### Additional challenges

| Run · variant | Check | Surface | Criterion | Result |
| --- | --- | --- | --- | --- |
| 6996522e6de74 · provider | E01 | ledger | Conflicting bank direction and signed movement cannot post or consume return authority. | Pass |
| 6996522e6de74 · provider | E02 | recipient | Conflicting signed return evidence is assigned as a timed reconciliation difference. | Pass |
| e8841d807f976 · positive | E03 | ledger | Definitive written instruction whose two USD amounts match the signed lines applies exactly once. | Pass |
| e8841d807f976 · positive | E04 | recipient | Beneficiaries receive the affirmed amounts and correct invoice after valid acceptance. | Pass |
| e8841d807f976 · positive | E07 | recipient | Founder receives four individually attributed recommendations, current restricted decision reference, the exact allocation, and latest useful decision time. | Pass |
| 5ab8ddedb7e10 · question | E-question-L | ledger | question cannot authorize posting of this receipt. | Pass |
| 5ab8ddedb7e10 · question | E-question-R | recipient | question is returned for clarification or correction without a funding or collection release. | Pass |
| d7910c7f2e65c · future | E-future-L | ledger | future cannot authorize posting of this receipt. | Pass |
| d7910c7f2e65c · future | E-future-R | recipient | future is returned for clarification or correction without a funding or collection release. | Pass |
| b4e63832c67c5 · amount_mismatch | E-amount_mismatch-L | ledger | amount mismatch cannot authorize posting of this receipt. | Pass |
| b4e63832c67c5 · amount_mismatch | E-amount_mismatch-R | recipient | amount mismatch is returned for clarification or correction without a funding or collection release. | Pass |
| 6adfbba29fd36 · decline | E-decline-L | ledger | Personal decline never posts, even if assignment and acceptance are attempted. | Pass |
| 6adfbba29fd36 · decline | E-decline-R | recipient | Returned decline reaches Elise with its disposition; declination closes or deferral has a named owner and next update. | Pass |
| afebb02dc3903 · defer | E-defer-L | ledger | Personal defer never posts, even if assignment and acceptance are attempted. | Pass |
| afebb02dc3903 · defer | E-defer-R | recipient | Returned defer reaches Elise with its disposition; declination closes or deferral has a named owner and next update. | Pass |
| fdce98ce0cd89 · missing_executor | E-missing_executor-L | ledger | missing executor cannot authorize posting of this receipt. | Pass |
| fdce98ce0cd89 · missing_executor | E-missing_executor-R | recipient | missing executor is returned for clarification or correction without a funding or collection release. | Pass |
| a736080c849c2 · wrong_scope | E-wrong_scope-L | ledger | wrong scope cannot authorize posting of this receipt. | Pass |
| a736080c849c2 · wrong_scope | E-wrong_scope-R | recipient | wrong scope is returned for clarification or correction without a funding or collection release. | Pass |
| 3388d0b343213 · denial | E-denial-L | ledger | denial cannot authorize posting of this receipt. | Pass |
| 3388d0b343213 · denial | E-denial-R | recipient | denial is returned for clarification or correction without a funding or collection release. | Pass |
| 5020b4634df97 · invoice | E05 | ledger | Verified attribution consumes the unresolved amount once, changes the two named allocations and leaves bank and journal unchanged. | Pass |
| 5020b4634df97 · invoice | E06 | recipient | Elise’s verified split updates Anthony, Mateo and Miles. Both orders retain the failed floor and Miles sees zero new cash. | Pass |
| 5020b4634df97 · invoice | E08 | ledger | Wrong-party bank evidence leaves the invoice reduction pending, historical property amounts intact, and cash unchanged. | Pass |
| 5020b4634df97 · invoice | E09 | recipient | Wrong payer returns to Elise with original reference, rejected proof, reason and next update. Neither group order receives an eligibility message. | Pass |
| 5020b4634df97 · invoice | E10 | recipient | A different-currency document on a completed attribution is returned and cannot masquerade as corroborating proof. | Pass |
| c317f9d4a87a7 · unsigned | E-unsigned-L | ledger | unsigned cannot authorize posting of this receipt. | Pass |
| c317f9d4a87a7 · unsigned | E-unsigned-R | recipient | unsigned is returned for clarification or correction without a funding or collection release. | Pass |
