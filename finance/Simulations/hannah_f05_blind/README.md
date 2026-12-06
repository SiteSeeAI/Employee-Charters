# Hannah Louise Bell · blind-scored role-design simulation
5 December 2026 · F05, Pricing and Cash Analyst

**First scored run: 30/30. Each case scored 10/10. All 17 critical checks passed.** The Council prepared the three briefs, exact-match scorer and rubric and locked their SHA-256 hashes before the respondent received the briefs. The respondent saw the cases and required answer fields. The Python replay models the filed v0.00 design with the six proposed corrections. Its structured outputs were frozen before running the scorer. Explanations are available for human assessment and carry no points. The Council set the exercise threshold at 27/30 overall, 8/10 in each case and all critical checks. The Founder retains the role-design assessment.

| Case | Observed result | Points |
|---|---|---:|
| Current proposal and mixed services | Harbor's effective plan supported 35% and advanced to Owen. Cedar photography at 25% stayed on hold despite 40% combined margin. | 10/10 |
| Partial receipt, reversal and extra visit | $1,300 net cash and $2,700 still collectible. The $900 increment comprised $250 binding and $650 conditional. Replayed reversal counted once. | 10/10 |
| Competing payments and expired decision | $2,500 verified less $1,300 reserved left $1,200 and a $450 shortfall. Expired authority held; current priority returned to the Founder. | 10/10 |

## Reproduce
From this directory, run the following with Python 3 and sha256sum installed.

```sh
sha256sum -c SHA256SUMS
sha256sum -c response.sha256
python3 run.py > /tmp/hannah-replay.json
python3 score.py /tmp/hannah-replay.json
```

The replay encodes the three briefs as numeric inputs and charter decisions. This is a synthetic software design simulation, not a deployed Hannah agent or a receiving-endpoint qualification test. The structured choices and arithmetic were scored. No money or messages were sent. The six recommendations have not been incorporated into the filed charter as part of this run.
