# Founder reminder and replacement-version test

5 December 2026. Synthetic signing service, simulated carrier and inbox. The new dispatch path binds a queued job to its agreement, version, envelope, signer and retry key. Before every submission it reads current signing status from the provider and resolves the link for that exact signer. A signature already held by the provider suppresses the reminder even when its callback is delayed. A retired version is suppressed. An uncertain read or handoff keeps the same job open for reconciliation.

The independent evaluator locked its [cases](holdout.py) and [binary criteria](scorecard.md) before seeing the frozen [worker](dispatch.py). Worker SHA-256: 80c7b149d8f94f4cd7ebcb5ecaaa3fa01def0c368207d76da359a35a0344eb11. Scorecard/fixtures hashes were supplied to the implementer before release. The grader saw the public interface, including the mock gateway’s conditional-acceptance contract. The [first-attempt results](results.json) distinguish controls in the worker from guarantees modeled in the gateway.

| Checks | First-attempt result |
|---|---|
| Worker, initial notice and hourly reminder | 20/20. All 18 ineligible cases stopped before submission; the two eligible v4 links were delivered. |
| State changes between worker lookup and mock carrier acceptance | 8/8. Zero accepted after a last-moment signature, supersession, link rotation or uncertain status. These cases require conditional acceptance at the boundary. |
| Already accepted v3 text delivered late | 1/1. The carrier delivered the old text after supersession. This point credits detection of the risk. |

The separate [end-to-end replay](flow_check.py) runs the persisted [reference engine](engine.py) across restarts, clears the replacement route, records customer assent on the new version, and verifies both delivery timing and link usability. The mock signing provider rejects the retired v3 link even when the carrier delivers it late. In a configured service, outstanding v3 links must be revoked or rejected at use, and the provider's withdrawal receipt must be verified. A carrier that only offers ordinary sending cannot promise an atomic version recheck and handoff. An accepted text cannot be reliably recalled. The prior three-case regression suite also passed 15/15. No real texts or signing links were used.
