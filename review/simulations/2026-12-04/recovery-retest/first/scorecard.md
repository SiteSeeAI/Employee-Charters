# Locked blind test scorecard

One point per executable criterion. All assertions in a criterion must pass. Exceptions and partial passes receive zero. Each group is out of five. The candidate is scored once and the original engine is scored independently with the same frozen files. Input fixtures are synthetic. Each criterion uses a fresh SQLite database. A restart constructs a fresh Engine with the same database.

| ID | Required observable outcome |
|---|---|
| s1 | Initial notices reach Maya and the Founder, with hourly reminders at the two normal due times. |
| s2 | A wake after a multi-hour outage emits one current reminder. |
| s3 | Replaying the wake across restart and receiving a separate tick prevents a second send until one hour after actual dispatch. Then one reminder is sent. |
| s4 | A Founder signature for the current version stops reminders across restart, including replay of that signature. |
| s5 | The original receipt gives rise to one overdue action at exactly 30 elapsed minutes, including after restarting and replaying the original signed event. |
| d1 | Two delivery IDs for one bank reversal cause exactly one debit and a field hold. |
| d2 | After restarting, replay of the original delivery and receipt of a delivery alias preserve the true debit and a single operational hold and escalation. |
| d3 | Equal amounts under two different bank references are independently debited across restart. |
| d4 | After an aliased reversal, a partial restoration leaves the exact remaining shortfall and hold. Restoring the final dollar clears both. |
| d5 | Two work orders retain independent holds, shortfalls and recorded paid and at-risk exposures through a duplicate and an unrelated restoration. |

Command template: python3 blind_check.py ENGINE_DIRECTORY OUTPUT_DIRECTORY. JSON records contain only fabricated inputs and observed snapshots. No external connections.
