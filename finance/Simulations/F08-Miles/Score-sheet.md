# Miles Atkinson · Independent scoring record
9 December 2026. These are offline software exercises with fictional transactions, recipients and dispositions. All judgments below are about the copies the simulated Founder received, plus the associated event record.

| Round | Sale | Holiday | January | Frozen criteria | Separate policy and continuity checks |
|---|---:|---:|---:|---:|---:|
| First blind output retained by the scorer | 8/10 | 10/10 | 10/10 | 28/30 | 2/6 |
| Interim policy correction | 8/10 | 10/10 | 10/10 | 28/30 | 4/6 |
| Corrected repeat of all three cases | 10/10 | 10/10 | 10/10 | 30/30 | 6/6 |

**Where the original lost points.** The sale report correctly explained $10,585 ending cash and the $1,500 customer credit. It qualified the treatment of the $15 fee but had no Miles-originated decision record or return receipt for that uncertainty. The January exercise demonstrated both independently. The case-specific scoring rule required them in the sale case. On the corrected run the Founder deferred the method choice, the decision returned through Maya, Daniel and Owen, and Miles kept the two margin presentations in the report.

**What changed in the notices.** The first copies lacked the dated daily text, a separately delivered January daily report with the customer and open decision inside it, the customer name in the urgent refund SMS, and the prepared urgent brief in the email. The interim output corrected the urgent customer notices. The final output also gave the Founder the date and secure daily report link, with the customer and actionable decision available after opening the January daily report. The independent scorer checked the recipient copies and recomputed their content digests from the displayed payloads. FIN-002 v0.01 §§4 and 6, the Founder’s 8 December D2 daily-report ruling, and FIN-004 v0.02 §§2–4 govern the supplemental checks. The 23- and 25-hour periods and restart checks were scored separately from the cases.

**Blind method.** The runner received the roles, source material and synthetic inputs. The evaluator received the frozen ten criteria per case. The original observations were scored before the runner received the two failed criteria. The corrected repeats used the same inputs after disclosure. The six supplemental checks were developed following verification of successor authority and are reported retrospectively for all three snapshots. No numeric threshold or live activation approval follows from these scores.

**Reproduce.** Run `python score.py first-observed/observations.json` or substitute `interim-run` or `retest`. Use `python policy_checks.py retest/observations.json` for the supplemental checks. Running each archived initial and final `run.py` against its adjacent fixture reproduced its observation JSON byte for byte. The interim output alone is retained for that stage. The rubric, per-round criterion sheets, recipient copies, dispatch histories, sources and digests are in this folder. No messages were sent to the actual Founder.

**Still unverified.** Production source completeness, read-only access, per-transaction policy lookup, absence of grants to post or transfer, recipient permissions, real channel results, uncertain-provider recovery, multi-day backlog, concurrent dispatch and independent reviewer coverage await system tests. The two ledger references in the sale report are model evidence; they do not prove a working feed or a second live check. A fixture's example accounting treatment supplies no precedent.
