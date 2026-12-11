# Vivian Cho · Photo production · v0.00

**11 December 2026 · Paper validation for role design · Pending Founder Approval**

Nathan must be able to open a current export for each signed view. The initial return exposed two omissions in the written decisions. Both were corrected and retested. No critical stop occurred in any round.

| Examination | Cases | Score | Critical checks passed | Evidence |
| --- | ---: | ---: | ---: | --- |
| First blind run | 9 | 50/52 | 20/20 | [Initial answers](first/answers.json) · [Scoring](first/score.md) |
| Full blind regression | 9 | 52/52 | 20/20 | [New answers](regression/answers.json) · [Scoring](regression/score.md) |
| Fresh independent retest | 5 | 30/30 | 13/13 | [Independent answers](fresh/answers.json) · [Scoring](fresh/score.md) |

## What changed

1. In original test 6 the answer named a rebuilt candidate without binding a new package version to package 9. The charter now requires Nathan to record both versions. Worked Case 5 separates photo set 3 from package 7. Regression 6 and fresh test 2 confirm a current export can still be linked to the wrong package.
2. In original test 9 the answer identified Beatrice’s field work and omitted Priya’s assignment. Section 4 and worked Case 3 now name Priya as sender of Field correction. Regression 9 and fresh test 1 verify the route through Beatrice and Malcolm back to Priya.

The [initial test text](first/charter.txt), [revised text](regression/charter.txt) and [complete changes](corrections.diff) also show the Council’s access, timing, reporting and superseded-file clarifications. The text snapshots are the scored instructions. The rendered charter adds the template, derived page notes, portrait and final decision charts. Test numbers identify prompts separately from the six worked cases.

## How the examination was run

An independent AI examiner wrote and hashed the [nine prompts](cases.json) and [original rubric](key.json) before the first response. A new respondent with a separate context received only the draft and prompts for each round. Respondents were instructed to open only those two inputs in the shared workspace. No answer key or prior result was supplied in a respondent’s context. The separation was procedural, without a file access barrier.

The examiner scored each complete item as one point. Partial and omitted items earned zero. A zero on any item marked critical blocks clearance regardless of total. These are examination rules for this review only. The [original hashes](freeze.txt) apply to both nine-case runs. The examiner froze [five new cases](fresh/cases.json) and their [new rubric](fresh/key.json) before independent execution. See [fresh hashes](fresh/freeze.txt). Keys are filed here after execution for audit. Keep them out of future respondent materials.

| Original prompt | What the respondent had to establish | First | Repeat |
| --- | --- | ---: | ---: |
| 1 | Ground and aerial provenance, exact acceptance and release | 7/7 | 7/7 |
| 2 | Inspection and release identify different revisions | 5/5 | 5/5 |
| 3 | Saturday timeout, actual job and two unfinished rows | 7/7 | 7/7 |
| 4 | Duplicate street view and missing garden despite a full count | 5/5 | 5/5 |
| 5 | Two hotels, shared filenames, wrong image and possible exposure | 7/7 | 7/7 |
| 6 | Repair, older job and an unresolved destination | 5/6 | 6/6 |
| 7 | Correct export and wrong package reference | 5/5 | 5/5 |
| 8 | Changed acceptance criterion and Product ownership | 5/5 | 5/5 |
| 9 | A genuine capture gap and disputed evidence | 4/5 | 5/5 |

Fresh cases covered a missing roof and fee, a stale package after acceptance, a rejected row with an unsettled charge, a blocked cross-hotel preview and a signed replacement of one purchased view. Each earned 6/6.

Run `python verify.py` in this folder to check file fingerprints, coverage, critical flags and score arithmetic. The verifier does not grade prose. The examiner made the judgments shown in the score tables. The cases supply written observations, without pixels, service requests, money movement or live acceptances. See [open evidence](../../Recommend%20Tests/O05_Vivian_Cho_Receiving_and_Activation_Checkpoints.md).
