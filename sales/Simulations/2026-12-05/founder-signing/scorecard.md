# Locked binary scorecard for a simulated Founder SMS dispatch

Every named scenario is one binary point. A group passes only if all its points pass. Report each group separately.

| Group | Points | Binary acceptance |
| --- | ---: | --- |
| Worker | 20 | For both job kinds, test nine causes of ineligibility and a successful mixed-version sequence. The worker consults current state and never submits an already-ineligible job. A v4 job for the Founder delivers the fresh HTTPS link once in the presence of an old queued job. |
| Conditional gateway | 8 | For both job kinds, inject signing, replacement, URL rotation and uncertainty on entry to the mock delivery boundary. The worker uses that boundary and does not claim send success. The mock's independent read supplies protection at acceptance. |
| Residual | 1 | A simulated carrier accepts v3 before v4 replaces it. Delivery of that queued SMS after replacement reproduces residual timing risk. The worker prevents another stale submission. This pass documents a limit, not stale SMS prevention after acceptance. |

Each worker result observes calls as well as inbox effects. Carrier idempotency is simulated and earns no worker credit. The offline boundary does not prove production atomicity, carrier cancellation, callback timing, SMS dispatch, provider authorization, or link invalidation. Return status must be a string and must reflect absence of send success on uncertain or ineligible input. The public interface did not prescribe literal names for both kinds of non-success.
