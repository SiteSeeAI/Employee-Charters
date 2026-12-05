# Final Sales closure and reply exercise · 5 December 2026

**6 of 6 groups passed in the final design simulation.** The controlling documents were Sales Department Charter v0.12 §11 and Sales dossier v0.04. The Founder’s 5 December directions apply immediately. The two formal policy letters await approval of their exact wording.

| Check | Observed result (CST) |
| --- | --- |
| Year-end calendar | December 12 open. All 21 dates December 14–January 3 closed to proactive outreach. January 4, 2027, January 3, 2028 and January 1, 2029 reopened. January 6, 2027 was closed to outreach. |
| Outreach | Zero submissions in the closure or at 07:59 January 4. One mailbox receipt at 08:04 on reopening, including after restart. |
| Saturday evening inquiry | Saturday 20:00 received, 20:08 accepted internally. Zero evening or 07:59 sends. One reply to the sender, Sunday 08:05. Duplicate input, restart and a further recovery produced no second reply. |
| Daytime holiday messages | December 25 inquiry received 10:00, answered 10:02. The thank-you at 10:04 received its own reply at 10:05. These are simulated times. |
| Information request retracted | The original request was acknowledged. The Sunday 09:10 retraction produced one personal acknowledgment at 09:12, zero sample deliveries after the due time and restart, and the service opportunity remained open. |
| Executed agreement | Customer acknowledgment at 11:02. An attempted premature disposition was rejected. Contract and billing stayed at existing terms pending the decision. The simulated Founder chose to keep the agreement in force. The case returned through Maya, Simone, Audrey and the commercial owner. One customer outcome dispatch at 11:15. |

The first run exposed a simulator defect: a later recovery rechecked the morning deadline of a reply that already had dispatch evidence. It stopped at 11:02. The queue selection was corrected to exclude completed sends before evaluating deadlines. All six groups then passed against the original criteria. The filed run produced eight local mailbox messages across all cases. The criteria and inputs are reproducible, with a separate message receipt for each actual test delivery.

The runner uses the filed December 5 promise/recovery engine, a test-only dispatch implementation, a durable local SQLite queue, a temporary Maildir mailbox and a simulated CST clock. Dispatch was observed in that mailbox. Sender actions, contract decisions and times are scenario inputs. Live delivery, production integration and employee qualification remain outside this result. The signed-contract case verifies routing of a supplied Founder decision. The prior full-team and provider checks remain tracked in [Sales issue #2](https://github.com/SiteSeeAI/Employee-Charters/issues/2).

[Criteria fixed before execution](criteria.md) · [Executable exercise](run.py) · [Observed records](results.json)

To reproduce from the sales branch, run `python3 review/simulations/2026-12-05/final-reply/run.py`. All example.invalid addresses stay within the local test mailbox. Production replies use the actual sender’s authorized thread.
