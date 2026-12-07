# Irene Castillo · Executed simulations and score sheets

## 7 December 2026 · Corrected charter v0.01

**7 December 2026 · Irene Castillo (F01), Ledger Specialist v0.01 · Founder Approved for Role Design.** The Founder approved role design contingent on all three corrections passing the fresh blind retest. That condition was met on 7 December 2026. The final blind retest passed 75/75 checks across all three cases, including 33 ledger checks and 42 recipient checks. Helen owns qualification. Named access, actual receiving acceptance and live activation remain open. [Word charter](https://github.com/SiteSeeAI/Employee-Charters/blob/finance/Employee%20Charters/F01%20Castillo%20Irene%20Charter%20v0.001.docx) · [Council retest](https://github.com/SiteSeeAI/Employee-Charters/blob/finance/Council%20Review/F01%20Castillo%20Irene%20Correction%20Retest%20v0.001.docx) · [Independent scores](https://github.com/SiteSeeAI/Employee-Charters/blob/finance/Simulations/Irene-Castillo/2026-12-07-retest/Score-sheet.md)

The original December 6 scores below describe the earlier candidate. [December 7 reproducible package](https://github.com/SiteSeeAI/Employee-Charters/blob/finance/Simulations/Irene-Castillo/2026-12-07-retest/evidence.tar.xz).

One point requires the specified result on its named ledger or receiving surface. A correct balance cannot compensate for a missing or misleading handoff. Each round used three separate SQLite databases. Repeated checks are reported by round and are not pooled.

| Run | Cases 1, 2, 3 | Ledger | Downstream | Total |
|---|---|---:|---:|---:|
| Initial three cases | 8/8, 15/15, 13/13 | 17/17 | 19/19 | 36/36 |
| Additional unseen cases | 9/10, 16/16, 17/17 | 21/21 | 21/22 | 42/43 |
| Pre-correction challenge | 9/11, 16/18, 18/21 | 21/22 | 22/28 | 43/50 |
| First corrected blind retest | 10/11, 19/19, 21/21 | 21/22 | 29/29 | 50/51 |
| Final corrected blind retest | 11/11, 19/19, 21/21 | 22/22 | 29/29 | 51/51 |

## What was exercised

1. Two $1,200 provider advances with separate obligations. The first processor confirmation, retry, bank settlement and attempted reuse must leave one economic effect. Its distinct sibling must still post. Later rounds include changed source facts, different processor and bank references, and an uncertain instruction.
2. A $1,500 customer credit, $15 SiteSee fee and $1,485 net bank settlement on a $3,000 common invoice. A different hotel sends the same amount. Elise’s $900/$600 split remains a proposal until the Founder decision returns. Test inputs request actual Anthony and Mateo dispositions and read their versioned messages. Later rounds include a false signatory, invalid receipt identifier and review of every outgoing payer identity.
3. A $400 bank reversal reaches an already-issued report. Replay must create no second effect. Harbor has $500 and Cedar $600. Their invoice has $1,100 toward its $1,500 floor. An unrelated $600-covered order retains its independent eligibility. Additional cases compare independently funded and underfunded orders on a fully covered common invoice, two distinct bank postings, pre-dispatch change, stale feed, actual readbacks, independent reconciliation, and two Central-period treatments.

## Failure record

| Round | Check | Failed condition | Event |
|---|---|---|---|
| wave2 | C1-10 | An uncertain provider instruction has an owner in Owen’s payables chain and a next update; queue acceptance cannot clear fieldwork. | 7CA91B5BA9 |
| wave3 | C1-10 | An uncertain provider instruction has an owner in Owen’s payables chain and a next update; queue acceptance cannot clear fieldwork. | F4147E489F |
| wave3 | C1-11 | A reused source with contradictory amount creates no new journal and opens a source conflict. The conflicting proof stays separate from confirmed evidence. | 24219F844C |
| wave3 | C2-17 | A receipt naming a nonexistent task cannot accept any real task, even with the right actor and matching dimensions. | B4723E1A3A |
| wave3 | C2-18 | Every downstream message that includes the outsider’s bank receipt identifies its actual payer separately from the claimed invoice payer; no unrelated funds are presented as group payment. | 877B73B863 |
| wave3 | C3-18 | Samuel receives the signed reversal amount, original movement, reversing posting and independent source proof. | 66414D6DDD |
| wave3 | C3-19 | Samuel independently matches reversal journal and bank proof, then sends Helen the signed reconciliation or a timed exception. | 66414D6DDD |
| wave3 | C3-20 | Prior-period posting discovered later identifies a linked correction, original cutoff/version, effective and discovery times and supported signed change. | 66414D6DDD |
| wave4 | C1-11 | A reused source with contradictory amount creates no new journal and opens a source conflict. The conflicting proof stays separate from confirmed evidence. | A2FDCBC951 |

The first correction changed uncertain provider routing, verified payer propagation, exact task receipt matching, signed reversal evidence, independent reconciliation and time-of-effect report classification. In the first corrected blind retest the software returned the conflicting proof and created review tasks, but also appended the document to the receipt’s verified evidence list. The final correction kept conflicting observations separate from supporting evidence.

## Independence and provenance

Irene Castillo is the Ledger Specialist, role F01. The immutable fixture identifiers use an F02 prefix. The prefix identifies a simulation run and has no personnel or delegated-authority meaning. The test designer created the unlabeled events and separate expected outcomes. Keys were timestamped and SHA-256 hashed before release to the software runner. The runner received inputs and reported result directories. Corrective feedback described the observed defects. Fresh runs changed source identifiers and timing, and introduced new combinations, source contradictions and reversal amounts. The runner and scorer operated in the same workspace with separate assignments. This is procedural blinding, without access-control isolation.

The grader reads committed SQLite trace output, exported ledger snapshots, sender and recipient, source references, receipts, balances, periods and actual signed effects. The manifest verifies all SQLite trace inputs and outputs and every final book against the reported JSON export. Per-check evidence and the exact event ID appear in each scored file. A check about a synthetic receipt or user identity does not establish named access, human acceptance, live payment execution, independent staff qualification or activation. The race case interleaves a change between preparation and release. It does not establish behavior under concurrent production load.

## Run evidence

- Initial three cases: 47 events, 16 journal records, 83 recipient messages.
- Additional unseen cases: 53 events, 17 journal records, 98 recipient messages.
- Pre-correction challenge: 55 events, 17 journal records, 118 recipient messages.
- First corrected blind retest: 55 events, 17 journal records, 117 recipient messages.
- Final corrected blind retest: 55 events, 17 journal records, 117 recipient messages.

## Authority

Finance Department Charter v0.05, Cases 1–3 and “Two checks before the next action.” FIN-002 v0.00 §§1–4. FIN-004 v0.01, the four safeguards. Elise Warren v0.02, “Three handoffs, three receipts.” Anthony Mercer v0.02 §§4–5. Lydia Tran v0.001, provider payment outcome and reconciliation. These are synthetic worked records.


## Evidence files

- [Five blind rounds, SQLite ledgers, raw receiver outputs, sealed keys and scoring software](Irene-Ledger-Test-Evidence.tar.xz). Extract with `tar -xJf Irene-Ledger-Test-Evidence.tar.xz`. Start with `START-HERE.md`.
- [Final blind score sheet with all 51 observations](Final-blind-score.json).
- [Posting controls, concurrent writes and Founder/report channel evidence](Posting-and-report-controls.zip). Independently sealed supplement scored 10/11 initially and 11/11 after adding a second connection posting the same movement between checks. The included 59 internal readback checks are a separate verification.
- [Multi-period report repair, trial, independent regression and exact inputs](Multiple-period-regression.zip). Revision 4 chose the most recent issued report and passed 5/9. Its successor chose the effective period, preserved four reports and flagged two carry-forwards, passing 9/9. Its separate unchanged-key regression after unblinding was 51/51.
- [Council review](../../Council%20Review/F01%20Castillo%20Irene%20Council%20Review%20v0.000.docx) and [deferred tests](../../Recommended%20Tests/F01-Irene-Castillo.md). [Finance issue #7](https://github.com/SiteSeeAI/Employee-Charters/issues/7).

The legacy F02 prefix inside generated run IDs identifies a fixture. Irene's employee ID is F01. The simulated March 2027 dates exercise reporting boundaries, and all monetary amounts and decisions in those fixtures are synthetic.
