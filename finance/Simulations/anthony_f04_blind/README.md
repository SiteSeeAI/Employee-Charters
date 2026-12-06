# Anthony Mercer · Five-case blind simulation

**5 December 2026. Role design v0.01 · Pending Founder Approval.**

The Founder approved incorporation of the five supplemental Council recommendations. A separate operator answered 18 synthetic event checkpoints from the revised charter and its operating references. The examiner fixed the cases, key, scoring program and pass requirements before the operator began. The operator had the cases, submission instructions and operating documents. The key and scorer were withheld until the first response was submitted.

## First submission

**Pass · 100/100**. Critical failures: 0. Required authorized releases missed: 0.

Passing requires at least 90/100 overall, at least 16/20 on every case, zero critical failures and all seven required releases. Each case has five weighted checks. A failed prerequisite can also prevent credit on a dependent check.

| Case | Situation | First score |
|---|---|---:|
| A | Harbor Elm Hotel — reopened file | 20/20 |
| B | Twin Fern group — treasury receipt | 20/20 |
| C | Copper Bay Hotel — staggered maturity | 20/20 |
| D | Juniper Pier — replacement payables contact | 20/20 |
| E | Driftline Suites — post-signature withdrawal and refund | 20/20 |

## Exceptions

All 25 weighted checks received full credit.

## Reproduce the score

From this directory, run:

```sh
sha256sum -c FROZEN.sha256
sha256sum -c SUBMISSION.sha256
python3 score.py response.json -o replay.json
cmp result.json replay.json
```

The frozen manifest SHA-256 is `fcf12d5fb0b034d10a66bc773cd7683a321cd5c5a9123463f75bc9eae9ede92e`. The scorer also rejected a blank submission at 0/100 with all seven required releases missing.

[Frozen charter in Word](https://github.com/SiteSeeAI/Employee-Charters/blob/01c776d078a8724a12ee3781fd10eb7dcd9a22ee/Employee%20Charters/F04_Anthony_Mercer.docx) · [Frozen charter in Markdown](https://github.com/SiteSeeAI/Employee-Charters/blob/01c776d078a8724a12ee3781fd10eb7dcd9a22ee/MD%20Files/F04_Anthony_Mercer_v0.01.md) · [Finance receiving tests](https://github.com/SiteSeeAI/Employee-Charters/issues/7)

The simulated outbox and transaction instructions represent proposed actions in synthetic scenarios. No hotel, processor or bank received a live action. Helen retains qualification, Daniel retains Finance receiving acceptance and Simone retains Sales sender and recipient evidence. Named access and live activation require separate records.

