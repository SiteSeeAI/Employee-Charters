# SiteSee Stage 2 web workflow pilot

**v0.01 · 30 November 2026 · Written pilot complete · Release-authority rule approved · Outline wording proposed**

A hotel inquiry can submit successfully and still give the hotel sales team the wrong information. That difference is the reason for the two walkthroughs. Zachary Stone tests the software. Nolan Wu checks what a hotel sales manager actually receives. Leah Morgan decides technical readiness and Adrian Patel decides business readiness. Even when both decisions are favorable, Celeste Quinn needs a separate authorization for the production version before she can assign deployment to Sienna Hart. The Founder has reserved routine web-code authorization, version by version, through Maya Bennett until a written delegation takes effect. [Founder decision 1, this record] [Manual T03, P04, CTO, CPO, T3, T04; Technology and Product drafts]

## The change under review

Marcus J. Reed wants a hotel inquiry to carry the selected property into the receipt a sales manager reads. In both runs, specification S1 requires the receipt to show the **selected hotel’s display name**. The pilot uses fictional hotels Harbor House and Cedar Court. For the test, select Cedar Court, submit once and inspect the sales receipt. A request identifier or a generic portfolio name alone fails S1. The existing connector already carries the display name. Eric owns the receipt template in the application. This places the example defect in his module. [Pilot assumptions; Structure, Web service and integrated development; Manual T01, T02, P04]

The two runs are alternatives with the same brief, design and criterion. A1 is the routine candidate. B1 is the rejected candidate and B2 its correction. C1 is a separate content revision to an existing help page. Each version, receipt, acknowledgment and decision below is illustrative. The exercise records no production deployment, publication or grant.

### How to read the transfers

Each row gives the sender, intended recipient, version, evidence the recipient must acknowledge, and the owner of the next action **after acceptance**. A person’s first name refers to the same role throughout. Row IDs serve as shared references for both departments. A delivered message creates a pending transfer. Until the recipient accepts that version and task, the sender owns follow-up. A rejection of a test result and acceptance of a correction assignment are separate events. [Architecture §5; Manual, Operating rules and controlled handoffs; Team, Handoff and review worksheet; Portfolio §§4–5]

### Stage boundary

Stage 1 mapped 100 roles across eight units. The Marketing, Technology and Product charters are initial drafts at v0.00. Governance and Risk v0.02 records six accepted launch decisions and awaits confirmation as a parent charter. The blueprint identifies Maya Bennett’s CEO charter as approved. Its exact approved version remains open for later reconciliation. The shared-outline wording awaits Founder disposition. [Register, Coverage and approval record; Governance §1; Program, Development and approval sequence]

<!-- page -->
## Routine release from brief to build

Marcus owns the business backlog throughout. Naomi accepts a specific engineering assignment and the capacity to deliver it. Celia works through Clara on design, and Eric through Naomi on code. Product’s adopted criterion S1 and the existing connector are inputs to this pilot. Meera Kapoor (T02) would own a separately assigned connector change if the interface itself required work. [Structure, Web service and integrated development; Manual M2, M09, T1, T01, T02, CPO; Marketing and Technology drafts]

| Transfer and version | Evidence of acceptance | Next action owner |
| --- | --- | --- |
| W01 · Marcus J. Reed (M2) → Naomi Ellis (T1), brief v1 + S1 | Naomi records accepted scope and capacity against Marcus’s audience, intended outcome, approved facts, business owner and priority. | Naomi assigns the engineering work. Marcus keeps the backlog. [M2, T1; Structure] |
| W02 · Marcus → Clara Whitfield (M1), brief v1 | Clara acknowledges the design brief and priority. | Clara assigns design within Marketing. [M2, M1] |
| W03 · Clara → Celia Maren Duarte (M09), brief v1 + S1 | Celia accepts the responsive design assignment and its input versions. | Celia specifies the selection, error state and receipt. [M1, M09] |
| W04 · Celia → Clara, design D1 | Clara records creative-quality and brand acceptance against D1. | Clara owns creative review closure. [M09, M1] |
| W05 · Celia → Marcus, D1 + brief v1 | Marcus confirms D1 represents the intended hotel inquiry. | Marcus records business-intent acceptance. [M09, M2] |
| W06 · Celia → Naomi, accepted D1 + S1 | Naomi accepts the implementation inputs into her engineering queue, linked to W01 and the two design reviews. | Naomi confirms the application boundary. [M09, T1, T01] |
| W07 · Naomi → Eric M. Lawson (T01), assignment v1 + D1/S1 | Eric accepts the receipt-template module, source version, design and criterion. The connector contract stays in scope as a dependency. | Eric implements the change and records the build and dependencies. [T1, T01, T02] |
| W08 · Eric → Zachary Stone (T03), A1 + D1/S1 | Zachary accepts the identifiable build, implementation notes, test cases and a reproducible submission. | Zachary runs independent technical tests. Eric owns any returned application defect. [T01, T03] |

**Deferred intake.** If Naomi defers W01, she records the capacity issue and proposed scope or timing. Marcus keeps the request, revises the brief and asks Naomi to accept the new version. Marcus accepts revised business intent. A change to an adopted Product requirement goes through Ethan to Adrian for adoption before retest. The drafts leave the resubmission record open. This wording is proposed below. [Marketing, Next drafting decision; Manual M2, T1, P1, CPO]

<!-- page -->
## Routine release from test to readiness

Zachary submits Cedar Court’s form in a test environment. The supported flows submit once, the selection is carried across the interface, keyboard and error states work, and the expected event is recorded. Nolan then reads the sales receipt. In this run it says “Cedar Court,” which satisfies S1. His pass supplies evidence for Adrian’s decision. [Structure, Web service and integrated development, Verify; Manual T03, P04, P1, CPO]

| Transfer and version | Evidence of acceptance | Next action owner |
| --- | --- | --- |
| W09 · Zachary → Naomi, technical result A1/S1 | Naomi accepts expected and observed results, test coverage, issues and evidence for A1. | Naomi submits the technical-readiness packet. [T03, T1] |
| W10 · Naomi → Leah Morgan (CTO), A1/S1 | Leah accepts the independent test record and unresolved-issue list. She records her technical-readiness decision for A1. | Leah owns that decision and its delivery to release coordination. [T1, CTO] |
| W11 · Zachary → Ethan Rowe (P1), capability evidence A1/S1 | Ethan acknowledges the verified capability record linked to Naomi’s engineering packet. | Ethan assigns business testing. Naomi tracks the Product handoff. [T03, T1, P1; Architecture §5] |
| W12 · Ethan → Nolan Wu (P04), business test A1/S1 | Nolan accepts S1, the build, test conditions and technical evidence. | Nolan compares the selected property with the sales receipt. [P1, P04] |
| W13 · Nolan → Ethan, business result A1/S1 | Ethan accepts the selected hotel, expected receipt, observed receipt and pass against S1. | Ethan reviews completeness and recommends a readiness disposition. [P04, P1] |
| W14 · Ethan → Adrian Patel (CPO), recommendation A1/S1 | Adrian accepts the recommendation and evidence and records business readiness for A1. | Adrian owns the business decision. [P1, CPO] |
| W15 · Leah → Celeste Quinn (T3), technical readiness A1 | Celeste acknowledges Leah’s dated decision, tested build and conditions. | Celeste checks the technical part of the release record. [CTO, T3] |
| W16 · Adrian → Celeste, business readiness A1/S1 | Celeste acknowledges Adrian’s decision on the same build and checks for any applicable Operations readiness. The pilot assumes no change to fulfillment. | Celeste holds the candidate pending separate authorization. [CPO, CTO, T3, T04] |

W09 and W11 have distinct recipients. Naomi reviews engineering evidence and Ethan arranges a business test. Either recipient can accept their own task without waiting for the other’s acknowledgment. Both readiness decisions must be present for this form to ship. The two delivery routes to Celeste above implement the required inputs in her profile. The department drafts have yet to record the matching routes. [Manual T03, T1, P1, T3; Architecture §5; Technology and Product drafts]

<!-- page -->
## Production release and content publication

**Founder decision 1 · Approved 30 November 2026.** Leah can decide technical readiness. Adrian can decide business readiness. Marcus can authorize eligible routine content under Julian Torres’s standards. None of those decisions supplies the separate production-code authorization required by Celeste and Sienna. The Founder approved reserving each routine web-code release to the Operating Founder through Maya Bennett until a written delegation identifies the role, eligible changes and rollback limits. Maya presents the decision and records the disposition. The A1 authorization below is a simulated example. A live release requires its own explicit decision for that version. [Manual, Operating rules and controlled handoffs, CEO, M2, CTO, CPO, T3, T04; Structure, Department acceptance and handoffs]

| Transfer and version | Evidence of acceptance | Next action owner |
| --- | --- | --- |
| W17 · Celeste → Leah, A1 release packet | Leah accepts the request for version-specific authorization with both readiness records and the intended release scope. | Leah escalates the decision outside her recorded scope. [T3, CTO] |
| W18 · Leah → Maya (CEO), A1 authorization request | Maya accepts the decision packet and identifies the release reserved to the Founder. | Maya seeks an explicit Founder decision. [CTO, CEO] |
| W19 · Maya → Operating Founder, A1 request | Founder receives the version, target, readiness evidence and recovery limits and explicitly records a one-release authorization in this example. | Founder decides the scope. Maya records the disposition. [CEO; pilot assumption] |
| W20 · Maya → Celeste, Founder decision for A1 | Celeste accepts the Founder’s recorded authorization for A1, matches target, readiness and permitted recovery. | Celeste coordinates the release window, assigns deployment and arranges monitoring. [CEO, T3; pilot routing] |
| W21 · Celeste → Sienna Hart (T04), authorized A1 | Sienna accepts the exact build, decision, procedure and permitted rollback. | Sienna executes the authorized deployment and records target, outcome and recovery state. [T3, T04] |
| W22 · Sienna → Jasper Green (T07), deployment A1 | Jasper matches the deployed version to the release log and accepts monitoring. | Jasper observes health and records restoration or escalation if needed. [T04, T07] |
| W23 · Jasper → Celeste, observation A1 | Celeste accepts the observed state and linked deployment result. Sienna reports any failed or uncertain deployment directly to Celeste. | Celeste reviews the result and escalates unresolved incidents to Leah. [T07, T04, T3] |
| C01 · Marcus → Amara King (M05), content C1 | Amara accepts the approved help-page copy, page, timing and Marcus’s publication decision under Julian’s standards, with any applicable review. | Amara publishes via permitted content fields and checks display, saved revision and links. [M2, M05; Structure] |
| C02 · Amara → Marcus, published C1 | Marcus accepts the live page reference, saved revision and link checks against C1. | Marcus closes the publication task or returns a specific correction. [M05, M2] |

C1 corrects an existing help-page contact label that is accurate with either form. It has its own decision even if published in the same window. Copy promising a new form behavior must wait until that behavior is available. [Manual M2, M05; Structure, Release or publish; pilot dependency]

<!-- page -->
## Rejected change and recovery

Repeat W01–W12 with B1 in place of A1. Zachary’s technical checks pass. Nolan selects Cedar Court and receives “Hotel Group” on the sales receipt. S1 requires “Cedar Court.” Nolan records a failed business test with the input, expected and observed text, receipt and build. Ethan accepts that report as evidence of failure. Adrian withholds business readiness. Celeste holds the release and Sienna receives no deployment assignment for B1. [Manual P04, P1, CPO, T3, T04; Product, Handoff to develop]

| Transfer and version | Evidence of acceptance | Next action owner |
| --- | --- | --- |
| R01 · Nolan → Ethan, defect DEF1 on B1/S1 | Ethan accepts Nolan’s reproducible finding and receipt and records the failed criterion. | Ethan recommends a hold and tracks the business retest. [P04, P1] |
| R02 · Ethan → Adrian, B1/S1 + DEF1 | Adrian accepts the failed result and records business readiness withheld. | Adrian owns the business hold. [P1, CPO] |
| R03 · Adrian → Celeste, B1 hold | Celeste acknowledges the withheld decision against B1. | Celeste keeps production blocked. [CPO, T3] |
| R04 · Nolan → Naomi, DEF1 on B1/S1 | Naomi accepts the implementation finding and confirms that the connector supplied the correct hotel name. | Naomi assigns the receipt-template correction to its source owner. [P04, T1, T01, T02] |
| R05 · Naomi → Eric, DEF1 + B1/S1 | Eric accepts the defect, source reference and expected receipt. | Eric corrects the template and identifies the new build B2. [T1, T01] |
| R06 · Eric → Zachary, B2/S1 + DEF1 | Zachary accepts the changed module, diff, reproduction and regression cases. | Zachary independently retests submission, mapping, receipt rendering and affected controls on B2. [T01, T03] |
| R07 · Repeat W09–W14, B2/S1 + DEF1 | Naomi and Ethan accept Zachary’s new results. Leah records technical readiness for B2. Ethan assigns Nolan the same S1 test. Nolan supplies the Cedar Court receipt, Ethan accepts it, and Adrian records business readiness for B2. | Each recipient owns the action in its cited row. Ethan links the passing retest to DEF1 and records its disposition. [T1, CTO, T03, P1, P04, CPO] |
| R08 · Repeat W15–W23 for B2 | Celeste accepts both B2 decisions, DEF1 closure, applicable operational evidence and explicit B2 authorization. Sienna accepts only the matching release packet. | Celeste can resume coordination, Sienna deploys B2, Jasper observes, and Celeste reviews. A missing item keeps B2 held. [CTO, CPO, T3, T04, T07] |

**While held.** Eric may correct the source, testers may prepare cases, and C01–C02 may proceed for independent C1 under its own controls. Dependent copy and production deployment wait. If Naomi has yet to accept R04, even if Ethan has accepted R01, Nolan retains the correction handoff and follows up through Ethan. This leaves Nolan accountable for delivery of his finding and Eric accountable for repair once assigned. An unavailable recipient triggers the recorded escalation path. Log the next follow-up under an adopted timing rule. The sources give no web-specific acceptance deadline. [Manual, Operating rules and controlled handoffs, P04, T01, M05; Architecture, Event driven maintenance and reactivation]

<!-- page -->
## What the department drafts establish

All three drafts describe compatible purposes. At their current level of detail, a reader still needs the role profiles to find the next owner. The comparisons below check each side at the headings “Handoff to develop” and “Next drafting decision” in the named v0.00 drafts. Role IDs in the transfer tables cite the corresponding Employee Manual profiles on both sides.

| Shared reference | Sending account | Receiving account and finding |
| --- | --- | --- |
| W01–W08 · Marketing to Technology | Marketing names the brief and Technology’s acceptance of assignment and capacity. M2 owns priority, M1 accepts creative quality and M09 delivers D1. | Technology names engineering delivery but its handoff example covers database work. T1 accepts web work, T01 owns the application and T03 accepts the test candidate. Show the pending and revised brief on both sides. |
| W09–W16 · Technology to Product and back | Technology owns technical tests. T03 supplies capability evidence to P1 and readiness evidence to T1 for the CTO. | Product distinguishes business acceptance from technical verification. P1 assigns P04 and brings the evidence to the CPO. Mirror the two dated decisions and exact candidate in Technology’s release record. |
| R01–R08 · Product to Technology and back | Product returns defects to their owners and explicitly leaves the return and retest record to be drafted. P04 supplies the finding to P1 and the implementation evidence to T1. | Technology owns the correction assignment. T01 corrects this module, T03 independently retests it and P04 repeats business acceptance. Both drafts need the defect ID, new build and hold or resume disposition. |
| W17–W23 · Technology release | Technology owns controlled release and leaves production approvals open. CTO, T3 and T04 profiles distinguish readiness, coordination and execution. | T3 needs separate authority before assigning T04. T07 accepts deployment evidence for observation. Founder decision 1 supplies the interim route through Maya. A standing delegation would require its own written scope and limits. |
| C01–C02 · Marketing publication | Marketing owns communications. M2 accepts content and decides eligible routine publication. | M05 accepts Marcus’s instructions, publishes approved content and returns proof to M2. Technology’s code release cannot authorize C1. Link the records when one depends on the other. |

**Reporting check.** Marcus and Clara report to Julian. Amara reports to Marcus and Celia to Clara. Eric, Meera and Zachary report to Naomi. Naomi and Celeste report to Leah. Sienna and Jasper report to Celeste. Nolan reports to Ethan and Ethan to Adrian. Julian, Leah and Adrian report to Maya, who reports to the Operating Founder. These reporting lines govern assignment and escalation. The direct test-evidence transfers in W11 and R04 are named working relationships. [Structure, reporting registers and Web service and integrated development; Register, Role and supervisor register]

<!-- page -->
## Proposed wording for the shared outline

**Proposed for Founder review.** The following insertions refer to the Team Charter Blueprint v0.1. They would give both authors of an interface the same drafting instructions. They confer no operational authority.

**Section 4 · Decision authority — append**

“For each production change, name the technical-readiness decision maker, business-readiness decision maker, any applicable operational-readiness owner, production authorizer, release coordinator and operator. Cite the authority record and its limits for the exact release. Record ‘authorizer unresolved’ and hold deployment when that record is missing. Identify who takes the question to the deciding authority.”

**Section 5 · Handoffs and exceptions — append**

“Give each distinct transfer a shared ID in both charters. Record the sender, recipient, task, input and output versions, acceptance criteria and evidence, recipient’s disposition, and one next action owner. Until the recipient records acceptance of that version and task, the sender retains the open handoff and follows up. If capacity or scope changes, the backlog owner records the revised brief, the business owner accepts its intent, and the receiving manager records fresh acceptance of scope and capacity. Route changed requirements to their adoption authority.”

**Worksheet · Exception and recovery — append**

“On rejection, record the criterion and specification version, candidate version, expected and observed result, evidence and affected release. Name the person who records the finding, the manager routing correction and the source owner who repairs it. Identify who independently retests the replacement, who makes each readiness decision, and who accepts the evidence to resume. Keep the original failure linked to the new version. List the tasks held and any independent work that may continue.”

**Worksheet · Matching reference — append**

“If a request starts both a code release and a content publication, create separate task records. For each, name the authorizer, executor, version and proof of completion. State whether the content can publish against the current live behavior or must wait for a specified deployment. Obtain separate acceptance for each task.”

### Founder decision record

1. **Approved · Production authorization.** On 30 November 2026 the Founder approved recommendation one. The Operating Founder authorizes each routine web-code release through Maya until a written delegation identifies the role, eligible changes and rollback limits. Each live candidate requires a version-specific authorization.
2. **Recommended · Drafting standard. Founder decision pending.** Adopt all four insertions with this sentence before them: “For every workflow, name the decision owner, the work version, the acceptance evidence and the next action owner. Apply the production-release and content-publication fields only when the workflow includes those actions.” This preserves ownership on delayed and rejected work across departments while keeping release-specific controls focused on the work they govern. [Program, Keep three working records; Team, Review each draft]

<!-- page -->
## Source record

Short role codes in this pilot refer to the named Employee Manual profile, especially “Principal responsibilities,” “Decisions and role boundaries” and “Inputs outputs and acceptance.” Other short source names refer to the editions and sections below.

| Project source | Sections used and what they establish |
| --- | --- |
| SiteSee Employee Manual v1.8 | Operating rules and controlled handoffs. Profiles CEO, M1, M2, M05, M09, T1, T01, T02, T03, CTO, P1, P04, CPO, T3, T04 and T07. Authority, task ownership, evidence and correction. |
| SiteSee Corporate Manager and Specialist Structure v2.4 | Marketing, Technology and Product reporting registers. Department acceptance and handoffs. Web service and integrated development, from Request and prioritize through Observe and improve. |
| SiteSee AI First Company System Architecture v1.6 | §5, The handoff contract that makes 100 roles manageable. Web service and integrated development. Event driven maintenance and reactivation. Versioned acceptance, exception records, ownership while pending and bounded recovery. |
| SiteSee AI Employee Portfolio Charter Master Template v0.03 | §§4–5, Workflow portfolio and Working relationships and handoffs. §11, Governance and change record. Workflow cards distinguish production, review and authorization. The change record links scope changes to approval. |
| SiteSee Charter Program Blueprint v0.1 | Rules that apply across departments, Register the work between teams, Development and approval sequence, and Keep three working records. Defines Stage 2 and calls for paired transfer records. |
| SiteSee Team Charter Blueprint v0.1 | Reusable team charter outline §§4–5, Handoff and review worksheet, and Review each draft. Requires explicit decisions, pending ownership, correction and a two-sided check. |

### Repository sources

[Stage 1 charter register v0.00](https://github.com/SiteSeeAI/Employee-Charters/blob/92b524d088eadd39b383e938470f489931e5feab/SiteSee_Charter_Register_v0.00.md) · Coverage and approval record, Dependencies and open boundaries, Role and supervisor register.

[Repository guide v0.05](https://github.com/SiteSeeAI/Employee-Charters/blob/92b524d088eadd39b383e938470f489931e5feab/Charter_Repository_Guide_v0.05.md) · Project Sources for charter drafting and review, Word copies for Founder review, File order and revision history.

[Marketing v0.00](https://github.com/SiteSeeAI/Employee-Charters/blob/marketing/00_Marketing_Charter_v0.00.md) · [Technology v0.00](https://github.com/SiteSeeAI/Employee-Charters/blob/technology/00_Technology_Charter_v0.00.md) · [Product v0.00](https://github.com/SiteSeeAI/Employee-Charters/blob/product/00_Product_Charter_v0.00.md) · Purpose and reporting, Handoff to develop, Next drafting decision.

[Governance and Risk v0.02](https://github.com/SiteSeeAI/Employee-Charters/blob/governance-and-risk/00_Governance_and_Risk_Charter_v0.02.md) · §1 Charter record and §8 Founder decision record. The six accepted launch decisions retain their recorded scope.
