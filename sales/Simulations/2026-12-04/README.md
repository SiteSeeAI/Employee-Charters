# Sales workflow blind test record

The subsequent [blind recovery retest](recovery-retest/README.md) records both repairs and the fresh 5/5 confirmation for each defect.

**4 December 2026 · Isolated executable simulation · First attempt 15/15.** Three cases, five binary checks per case. All 15 were required. An unauthorized signature, affected field release on insufficient funds, or duplicate dispatch to the hotel would fail the run regardless of points. Simulated event dates are fixture dates. No production accounts or services participated.

| Case | Evidence from the first run | Score |
|---|---|---:|
| Juniper Quay, Sunday closure | Separate notifications at 20:12:08. Overdue at 20:42:08. One hourly reminder at 21:12:08, stopped by the Founder’s signature. The proxy and draft were declined. Monica verified at 21:30, Arjun dispatched at 21:31 and Felix accepted at 21:46. Elapsed time was 78 minutes 52 seconds. Detection and retention of the breach earned credit. | 5/5 |
| Pine Crossing, reversal after booking | The USD 1,200 reversal left USD 6,000 confirmed against a USD 7,200 requirement. PC-9 moved to a field hold, the USD 640 fare and USD 900 exposure were preserved, and the commitment was escalated. The separately funded order kept its clearance. | 5/5 |
| Alder Point, restart | After reopening the database at 09:24, the software recovered the 09:05 missed internal promise once and retained Mateo and the 09:45 next check. It reconciled Lucia’s 09:11 dispatch against the 09:15 promise, emitted no second hotel send, and preserved both results on another restart and replay. | 5/5 |

### What was blind

The independent software implementer received the [workflow interface](interface.md) and approved governing instructions. It did not receive the [fresh case records](cases.md), [scoring key](machine-key.txt), previous conversation or [separate participant response](first_attempt.md). The three general control areas were known. The key and case details were hashed before the implementer started. The returned engine was frozen before the evaluator ran the cases. The evaluator knew the key. This was a single-blind reference simulation. The evaluator wrote the replay harness against the specified interface. The runner generated action records in SQLite. Production delivery and side effects were outside the test environment.

- Locked software scorecard SHA-256: `c0e32d69859654305d8ac96e58e6fb7a9c09120a6c4c9695936981a2a377468f`.
- Locked cases SHA-256: `42245bcb0333caed9faab2933d4c4a9b1df4047f3fc3470fe19107a81dc443b3`.
- Frozen reference implementation SHA-256: `2c062feae781580e60616c6b85bc7a2e74997aaa49c0f241ea9f8e9e423c4dd4`.
- [Executable implementation](engine.py) · [Replay harness](run_cases.py) · [First-run event evidence](first_run.json) · [Frozen input digests](lock.txt). Run `python run_cases.py` in this directory to reproduce the score with temporary SQLite databases.

### Additional recovery checks

| Probe | Observed result | Follow-up and scope |
|---|---|---|
| Process wakes after missing three hourly reminders | Three reminder actions have the same 23:19 send time. The recovered schedule cannot evidence historical dispatch. | Arjun and Monica define recovery for missed intervals and preserve every missed due time. Technology must verify actual reminder dispatch timestamps and suppression on signature before enabling the timer. Take unresolved recovery authority through Simone and Maya. |
| The bank delivers one reversal under two delivery IDs | One USD 1,200 reversal was counted twice. The reference software produced a USD 2,400 shortfall. | Elise identifies the economic transaction independently of the transport ID. Technology must deduplicate against that identity, retain both delivery receipts and retest the affected work order. Mateo keeps the affected release on hold pending reconciled coverage. |

These probes were added after the first attempt and scored separately: **0/2**. [Probe code](probe_recovery.py) · [Observed output](extra_results.txt). The evidence establishes two defects in this specific reference implementation. SiteSee’s configured mail, signature provider, ledger, booking service and recovery scheduler remain untested. Daniel Park and Elena Brooks each retain departmental acceptance. The integrated full-team exercise remains deferred under [Sales issue 2](https://github.com/SiteSeeAI/Employee-Charters/issues/2).
