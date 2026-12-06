# David Okafor · Third Council review and regression evidence

6 December 2026 · Role design approved · Live activation on hold.

The first run used the unmodified Finance validator from commit `740f2076253a5a07c554117f8029ff7faeb02735`, blob `e6007864f774745c3d228d8997bfc7f739046ed8`. The five scenario expectations were written before that run. The original inputs, output, and hashes remain here. The receipt probe calls the original nested receipt function against fresh receipts before the original demonstration. No processor or ledger endpoint was connected.

| Scenario | First result | Corrected rerun |
|---|---|---|
| Wrong-job first, replay and combined allocation | Failed. The first wrong job was accepted and a later correct job was held. A valid second allocation was rejected. | Rejected claims consume nothing. Each expressly authorized line can be accepted once. The two accepted lines total $2,400. |
| Terminal partial refund | Unverified. Four snapshots returned the right ceilings, but there was no reservation or posting history. | A $900 reservation, $500 terminal settlement and $800 initial entitlement produce one $500 posting, $400 unused reservation released once, and $300 available for a new decision. |
| Founder decision and executor | Unverified. Six preflight responses advised submission. No decision history, recipient assignment or submission evidence was available. | Blocked paths produce zero submissions. Two deliveries of the eligible instruction produce one local submission row and the same reference. |
| Missing order link and stale notice | Failed. The second dependent order dropped out of the hold and the old notice signaled readiness. | Elise owns the mapping exception. Aaron and Beatrice record separate receipts for both affected orders. An independently funded order retains its own funding state. Replaying an older status leaves the hold in place. |
| Cumulative provider reporting | Failed. The posted components returned were $1,100, $1,100 and $1,200. | Verified additions were $1,100, $0 and $100. Two local ledger rows total $1,200. Mateo’s full-payment receipt separately clears the field gate. |

The five corrected sequences passed 34 assertions. The original 30 regression checks also passed. These are deterministic design tests. The model uses seeded signed scope, verified processor observations and simulated Founder identity, assignment and recipient events. Production authentication, external submission, concurrency across services, independent receiving acceptance and live activation remain under Finance issue #7.

## Reproduce using Python 3.9 or later

Run from this folder with Central time-zone data installed.

```sh
sha256sum -c first_evidence.sha256
python first_run.py > /tmp/f06-first.json
cmp first_results.json /tmp/f06-first.json
python sequence_checks.py > /tmp/f06-sequence.json
cmp sequence_results.json /tmp/f06-sequence.json
python validation_checks.py > /tmp/f06-legacy.txt
cmp results.txt /tmp/f06-legacy.txt
```

[Preserved first results](first_results.json) · [Corrected sequence results](sequence_results.json) · [Original 30 regression results](results.txt) · [Integrated receiving tests](https://github.com/SiteSeeAI/Employee-Charters/issues/7)
