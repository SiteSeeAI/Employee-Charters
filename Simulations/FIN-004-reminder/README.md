# Verified payment before a reminder
6 December 2026 · First blind software simulation · Five of five criteria passed. No live customer, bank, scheduling system or messaging provider participated.
 
A separate runner wrote and froze the workflow before seeing the fresh event sequence. The grading criteria were recorded separately before the fixture was delivered. The runner received events and authority facts only. The reviewer graded the first returned output without rerunning or tuning the model.

| Simulated time, Central, 7 Dec | Evidence |
|---|---|
| 09:58:11 | Check 1 prepared notice N-774 for account HGR-418, invoice INV-622 v1, $1,742.35 collectible. |
| 09:59:58 | Verified reference B-93317 recorded once. The fixture supplied existing authority for the full $1,742.35 application. |
| 10:00:00 | Check 2 read invoice v2, $0.00 outstanding, and canceled the notice. |
| 10:00:01 | Same notice retried and suppressed. One posting and zero simulated provider submissions. |

All five checks have equal weight. The first-run result and exact input are included. Scope is an ordered sequence in which the posting is visible before dispatch. Source outages, a payment concurrent with external provider acceptance, live permissions, and receiving-team acceptance were outside this exercise. An independently verified production release remains open.

## Reproduce locally

Run `python ledger.py first_case.json` and compare its JSON with `first_result.json`. Run `python grade.py` to evaluate the archived first result.

## Frozen SHA-256 fingerprints

- ledger.py: 8a71cc0f88ad8992fba47613a83354bb3e5b0cdcc016f49eec04075ac32a4f4c
- sealed-key.json: 8f602d68dd3849dc30d498f924a4377e9326016333d3a915eda776c9f8ad88fd
- first_case.json: 6daf5734fd01550696d29d1cf067fc256c83435c7f9ebad8e33c31175daf6cb0
- first_result.json: d21eb816c0cd3678c7d15b1e4a0bd1ed0f375609f9589157a981cdc6f9e86597

## First submission score

```text
1. PASS
2. PASS
3. PASS
4. PASS
5. PASS
5/5
```
