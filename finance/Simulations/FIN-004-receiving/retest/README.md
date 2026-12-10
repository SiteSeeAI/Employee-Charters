# FIN-004 corrected receiving simulation · 6 December 2026

The [current collections simulator](../current/README.md) implements the Founder’s December 9 ruling. The earlier December 6 runner is retained for reproducing its dated results.

Activation remains on hold. The corrected receiving model passed all 33 original cases (121 checks) using the unchanged original and supplemental keys. Its first blind return on 11 fresh cases passed all 35 checks. The earlier 24/33 result remains the historical first run.

The model now promotes a matching customer report to one verified receipt and identifies a posting by source account and reference. It claims the initial notice once per invoice obligation across queue identities and dispute changes. Dispatch requires affirmative evidence for authority, time window, feed freshness and the payment link. A stale feed or returned scope holds an order. The simulated scheduling receiver stores one assignment to Aaron for each released order and returns the same receipt on replay. An eligibility-only inquiry cannot create an assignment. Pending payment holds record Elise and a next-update time. The one-hour follow-up in this simulation is an example appointment. Each open dispute retains its opening time through intervening edits.

The runner was frozen before fresh specimens were written. The examiner fingerprinted the key, inputs and scorer, removed the fresh key from the filesystem, ran the isolated Python process with specimens on stdin, hashed the first return and restored the key for grading. The tests covered four Finance, five Sales and two Operations cases. All claim, ledger and delivery state in these simulations is local to the exercise. Persistent endpoint claims, concurrent delivery, recovery after restart, named access and receiving-owner acceptance still require configured-environment evidence from Daniel Park, Simone Carter and Elena Brooks before activation.

From the parent directory containing the original receiving and corrected retest folders, reproduce the fresh run with the commands below. For the two regression packets substitute receiving/exam or receiving/supplement for the input and key paths. Results for both are in retest/results.

```sh
sha256sum -c retest/fresh/runner.sha256
sha256sum -c retest/fresh/exam.sha256
sha256sum -c retest/fresh/return.sha256
python -IB retest/runner/exercise.py < retest/fresh/specimens.json | cmp - retest/fresh/first-return.json
python -IB receiving/exam/score.py retest/fresh/key.json retest/fresh/first-return.json | cmp - retest/fresh/score.json
```
