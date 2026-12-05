# Elise Warren · Billing receiving simulation

**5 December 2026.** The first reference model passed the 12 planned tests. Three additional cases failed on that same model. After correcting the simulated procedures, all 15 tests passed. Elise’s charter v0.00 remains Pending Founder Approval. The five later Council proposals and the three refinements tested here are submitted as design evidence.

The fixtures exercise synthetic payer, invoice, bank, Sales intake, schedule, dispatch and collection records. Amounts use integer US cents. The first 12 tests were written and hashed before the billing model was implemented. The three follow-up tests were written after that run, then exercised before and after corrections with identical assertions. This was a deterministic development test performed by the same author. The test suite does not provide an independent blind qualification score.

## Three failures and corrections

| Receiving boundary | First result | Corrected result and receiving owner |
|---|---|---|
| Sales intake and Operations completion notices both lost | A completed $2,000 final milestone disappeared from the billing queue and the daily exception list. | Compare the signed milestone source and job-wide completion evidence to the billing register even if the billing row is absent. Elise recovers the original obligation once and obtains exact personal authorization. Helen reviews the discrepancy. |
| Hotel pays while a bounced invoice awaits redelivery | A repaired contact could still receive the original $1,500 payment request after the balance reached zero. | Check the current invoice revision, balance revision, collectible amount and destination immediately before resend. Suppress the obsolete payment request and retain the original failed delivery. Elise verifies the balance and Felix coordinates the assigned communicator. |
| The same bank reversal reference arrives with incompatible facts | A $3,000 invoice had $1,800 applied. A $100 reversal left $1,700. A later message on the same reference claimed a $500 reversal. The model raised a discrepancy but left the order eligible. | Preserve the booked $1,700 credit, hold the affected schedule and dispatch, and notify Samuel, Helen and Mateo. Samuel reconciles the source. The conflicting amount is never posted as an additional reversal. |

## Planned cases

| Group | What the tests checked |
|---|---|
| Payer, invoice and Sales | Wrong or superseded payment link, correct-link replay, one registered invoice, fulfillment-copy return, missing signed source, duplicate issue, changed amount with obsolete personal authority. |
| Deposit, Operations and collection | One $3,000 group invoice, $1,500 gross, $1,485 settlement, $15 SiteSee fee, exact $900/$600 allocation, both holds after reversal, stale release, preserved travel cost, separate funded order, replay versus a second genuine $400 reversal, and a collection demand queued before a dispute. |
| Real Estate | Two $1,000 receipts against the $2,000 down installment, job-wide field completion, distinct vendor asset-check-in gate, one authorized final invoice and recovery from a missing completion message. |
| Overpayment and settlement batches | Two genuine $1,500 receipts for one remaining $1,500 balance leave $1,500 unapplied. The same payment replay adds zero. A $1,485 pooled payout from two unrelated payers cannot fund the group invoice, even when its total and $15 fee match the group example. |
| Booking deadline and invoice delivery | A 09:58 bank posting observed at 10:06 against a 10:00 deadline preserves the timely posting and an intervening booking. A single confirmed hard bounce triggers one correction task. A verified redelivery retains the invoice and deadline. |

The simulated endpoints treat the signed evidence, bank posting, verified recipient and returned Founder authorization as input fixtures. They do not exercise actual credentials, the in-service decision channel, bank settlement, email delivery, concurrency, database durability or a live field schedule. The open receiving tests in [Finance issue 7](https://github.com/SiteSeeAI/Employee-Charters/issues/7) require separate receipts from Finance, Operations and Sales.

## Reproduce the run

Run `python -m unittest discover -v` in this directory with Python 3.10 or later and IANA Central time zone data. To reproduce the original failures and the corrected results, run `python replay.py` with the standard `patch` utility available. This reconstructs the earlier model in a temporary directory, checks the frozen test-file hash and compares scores. [Recorded results](results.json).

The prior department software suite was rerun separately against the [pinned Finance source](https://github.com/SiteSeeAI/Employee-Charters/tree/2f67421e1be89a43946b9cac2d59273a4a17f412/review/simulations). Its 18 original tests passed. Its existing group-allocation probe again released Harbor and Cedar without a Founder allocation. The first test of the new model explicitly requires zero releases in that state. This finding concerns the older department reference model. Its implementation was preserved.

[Elise’s tested charter v0.00](https://github.com/SiteSeeAI/Employee-Charters/blob/2f67421e1be89a43946b9cac2d59273a4a17f412/review/SiteSee_Elise_Warren_F03_Employee_Charter_v0.00.md) · [Combined Council review](https://github.com/SiteSeeAI/Employee-Charters/blob/2f67421e1be89a43946b9cac2d59273a4a17f412/review/SiteSee_Elise_Warren_F03_Council_Review_v0.00.md)
