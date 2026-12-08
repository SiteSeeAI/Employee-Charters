# Two release-timing tests · 6 December 2026

Two deterministic design tests passed. SQLite executed the version and feed-health condition in the same update that claimed a queued notice. A simulated provider retained its accepted submission through a lost response. The checks use synthetic obligations and no external service. These follow-ups were not blind. The [original blind result](../FIN-004-reminder/README.md) remains separately reproducible.

PASS 1. Feed gap held hotel 1. Independent hotel 2 continued. Later settlement blocked the stale claim.
PASS 2. Payment posted after provider acceptance. Unknown result reconciled to one sent notice. Zero resends.

Reproduce with `python check_release.py`. The examples assume that ingestion reports the gap correctly. Live feed-health detection, provider reconciliation, scheduling integration and receiving acceptance require separate evidence.
