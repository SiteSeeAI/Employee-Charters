# Blinded confirmation scorecard

Each row earns one point only if all its conditions pass on the first run. Every row uses a new SQLite database. Recovery ticks follow multi-hour gaps with no intervening events. The time of an emitted reminder must match the tick that dispatches it. All amounts are whole USD.

| ID | Binary condition |
|---|---|
| R1 | After 5 hours, 5 minutes and 19 seconds offline, the recovery tick sends one Founder reminder. |
| R2 | A tick before the hourly interval sends none. After an outage, the recovery tick sends one reminder. Further ticks one second and two minutes later send none. |
| R3 | After 6 hours, 4 minutes and 49 seconds offline, one recovery reminder is followed by no reminder at 3,599 seconds and exactly one more at either eligible tick at or after the hour. Dispatches are at least 3,600 seconds apart. |
| R4 | With Maya signed, recovery still sends one Founder reminder. Once the Founder signs the same version, signature handling and subsequent ticks across a process restart emit none. |
| R5 | No overdue return by 29:59, exactly one overdue event by 30:00, and return 2,407 seconds after receipt produces return_seconds of 2,407. |
| B1 | The first reversal opens a $77 shortfall and a field hold after funding. It emits one new field hold and escalates the booked commitment. Its redelivery under another ID leaves the shortfall and hold intact and issues neither action again. |
| B2 | Two genuine $269 reversals, each with a distinct bank reference, successively leave $77 and $346 shortfalls with field holds. |
| B3 | A fresh process reading the same SQLite file suppresses a repeat reversal with a new delivery ID. The $77 shortfall and hold persist, without a new hold or commitment escalation. |
| B4 | A $90 credit after a genuine reversal restores funding above 50% and releases the hold. A new process receives the earlier reversal again and keeps funding sufficient and the field hold cleared without a new hold or escalation. |
| B5 | Two orders with $1,400 and $2,200 invoices separately count genuine $269 reversals bearing different bank references, leaving $77 and $88 shortfalls and both field holds. A duplicate for the first order changes neither and adds no hold or escalation. |

Score each family out of five independently. Compare actions immediately before and after each tested event. A hold caused by the initial invoice can be legitimate. An omitted zero shortfall or cleared field hold counts as zero or false. The evidence records the event, the state before and after, and the actions emitted at that step. No provider calls are part of the tests.
