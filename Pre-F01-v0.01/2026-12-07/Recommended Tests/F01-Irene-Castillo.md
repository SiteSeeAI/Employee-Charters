# Irene Castillo · Recommended tests before live activation

[Finance test issue #7](https://github.com/SiteSeeAI/Employee-Charters/issues/7). Role design is pending Founder approval. The executed cases and scored artifacts are in [Simulations](../Simulations/Irene-Castillo/README.md).

| Owner | Deferred check | Evidence that closes the check |
| --- | --- | --- |
| Helen, Irene and Technology | Test the configured bank, processor and ledger with separate identities, two writers, delayed feeds, a lost commit acknowledgment and restart. | Versioned snapshots for both checks, actual watermarks, one source-account posting, original-attempt recovery, no duplicate and unaffected work proceeding. |
| Samuel and Helen | Receive blind bank/processor statements independently of the poster, including a batch, partial settlement, disputed match, reversal and conflicting source. | Read-only source access separate from Irene, exact match/return and Helen’s signed acceptance or assigned discrepancy. Record Helen’s correction assignment and independent recheck. |
| Elise, Anthony, Mateo, Simone Carter and Elena Brooks | Test actual order-specific release and hold, cash received unapplied and a same-name foreign payer. Change the ledger after notice preparation and after provider submission. | Exact scheduling receipt for each eligible order; correct payer-visible payment link, amount and contact window. For an uncertain already-submitted message, one reconciled provider result before retry and distinct sender receipt. |
| Daniel, Miles and Maya | Rehearse multi-period corrections, Central holidays and DST, missed wakes, a missing statement, channel outage and conflicting signatory replies. | Original reports preserved, subsequent-effective update distinguished from corrected prior period, later carry-forward traced. Check access to the secure link with dissent and pending reviews, authenticated return, SMS-first and email dispatch, failed-channel-only recovery and delivery histories. |
| Helen, Daniel and receiving supervisors | Qualify Irene against unseen source records, approve named ledger-only permissions and document reciprocal acceptance separately. | Signed and dated evaluation, source permissions and segregation, and exact task/version acceptance by Daniel for Finance, Simone for Sales and Elena for Operations. Live activation needs its own decision and evidence. |

The simulated multiple-period correction and two-connection race already ran. The deferred checks above use the configured systems and actual receiving identities.
