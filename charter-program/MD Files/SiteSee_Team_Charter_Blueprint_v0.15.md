# SiteSee Team Charter Blueprint

v0.15  |  Shared drafting standard updated 3 December 2026

Use this blueprint to write and compare departmental charters. A reader should be able to identify the outcome a team owns, the decisions it can make, and the point at which another team takes responsibility. Once approved, the team charter sets the limits for individual employee charters.

### Sources and their authority

| Use this source | For this decision |
| --- | --- |
| Corporate Manager and Specialist Structure v2.4 | Establish the reporting line and named handoff route. Use the current register when a historical change entry describes an earlier structure. |
| Employee Manual v1.8 | Identify each employee by role ID and check the work assigned to that role. Preserve the distinction between doing, reviewing and authorizing the work. |
| AI First Company System Architecture v1.6 | Trace the event that starts the work, the record that carries it, the acceptance event and the exception path. Check the difference between planned capability and current operating status. |
| AI Employee Portfolio Charter Master Template v0.03 | Adapt its workflow, authority, review and change records to the team level. Keep the full job description and individual qualification plan in the employee portfolio. |
| Charter Program Blueprint v0.1 | Use “Development and approval sequence” and “Keep three working records” to record the parent version, linked handoffs and Founder decisions. |
| Maya Bennett CEO Charter v1.1 | Consult §§3 and 11 for executive escalation, delegation and the recorded disposition. Verify any claimed authority against the applicable Founder decision. See the review note on the final page. |

### Where external research belongs

For ideas.  Use relevant operating practices to uncover a missing decision or an overlooked failure case. Record the problem the idea would solve and mark the change Proposed.

For verification.  Check a technical or standards claim against the issuing body or vendor. Record the source, section or URL, date checked and claim supported. An internal record or Founder decision establishes who may act for SiteSee.

## Reusable team charter outline

Copy these sections into each department draft. Give a short reason when a section is inapplicable. Add detail where a reader needs it to make a decision or handle an exception.

For every workflow, name the decision owner, the work version, the acceptance evidence and the next action owner. Apply the production-release and content-publication fields only when the workflow includes those actions.

| Charter section | What to write |
| --- | --- |
| 1   Charter record | Team, accountable executive and role ID, reporting line, charter version, status, reviewer and approval record. |
| 2   Purpose and outcomes | Explain in two or three sentences why the team exists, who relies on it and what result it owns. Name the evidence that shows the work is complete. |
| 3   Functions and scope | For each recurring function, identify its owner by role ID, trigger and deliverable. Identify shared contributors and the adjacent team that owns any related work outside this scope. |
| 4   Decision authority | For each material decision, specify who may act, who reviews, who approves, the adopted limit and the escalation route. Cite the governing section or decision. Record an unresolved limit as an open question.<br>For each production change, name the technical-readiness decision maker, business-readiness decision maker, any applicable operational-readiness owner, production authorizer, release coordinator and operator. Cite the authority record and its limits for the exact release. Record ‘authorizer unresolved’ and hold deployment when that record is missing. Identify who takes the question to the deciding authority. |
| 5   Handoffs and exceptions | Use one handoff record per distinct transfer. Match the inbound and outbound accounts. Include correction, delay and escalation paths.<br>Give each distinct transfer a shared ID in both charters. Record the sender, recipient, task, input and output versions, acceptance criteria and evidence, recipient’s disposition, and one next action owner. Until the recipient records acceptance of that version and task, the sender retains the open handoff and follows up. If capacity or scope changes, the backlog owner records the revised brief, the business owner accepts its intent, and the receiving manager records fresh acceptance of scope and capacity. Route changed requirements to their adoption authority. |
| 6   Controls and performance | Identify applicable standards, tools, data access, review duties, qualification and maintenance dependencies. State what the team measures, who reviews it and which thresholds have been adopted. |
| 7   Employee charter limits | Identify the team decisions that can be delegated, the roles eligible to receive them and the limits each employee charter must carry forward. Reference separate access, qualification and activation decisions. |
| 8   Sources and revisions | List the governing section, role ID or decision for material claims. Track proposed changes, open decisions, affected teams, reviewer and disposition at each revision. |

### Writing test

Use the verb the source supports. “Reviews the proposal” and “approves the proposal” give a manager different duties. Cut any sentence that repeats a heading or leaves the reader guessing who acts.

## Handoff and review worksheet

### Repeat for each transfer

| Field | Enter in the charter |
| --- | --- |
| Trigger and record | What event starts the transfer? Which work item, deliverable and supporting evidence travel together? |
| People and acceptance | Name the sending and receiving roles. Specify the acceptance criteria, how acceptance is recorded, and who owns the work before and after that event. |
| Exception and recovery | Who corrects an incomplete item? Who follows up on a pending transfer? What triggers escalation or resubmission? Cite any adopted deadline.<br>On rejection, record the criterion and specification version, candidate version, expected and observed result, evidence and affected release. Name the person who records the finding, the manager routing correction and the source owner who repairs it. Identify who independently retests the replacement, who makes each readiness decision, and who accepts the evidence to resume. Keep the original failure linked to the new version. List the tasks held and any independent work that may continue. |
| Matching reference | Identify the counterpart charter and section. Mark the cross-check pending until both descriptions agree.<br>If a request starts both a code release and a content publication, create separate task records. For each, name the authorizer, executor, version and proof of completion. State whether the content can publish against the current live behavior or must wait for a specified deployment. Obtain separate acceptance for each task. |

### Example from SiteSee Sales

For a property-level opportunity that expands to a group, the representative flags it through Rafael and Kiara. The source owner closes the transfer only after the receiving enterprise executive accepts it. The structure establishes that sequence. If a draft specifies a deadline for acceptance, the reviewer should be able to trace it to an adopted decision.

Source · Corporate Manager and Specialist Structure v2.4, Sales and database management.

### Review each draft

Coverage.  Compare the functions with the role register in both directions. Account for every assigned role and identify the owner of every listed function.

Scenario check.  Walk a normal delivery, a returned item and a pending acceptance through both charters. At each step identify one active owner and the action that moves the work forward.

Revision and approval.  Record what changed, why, who is affected and which decisions remain open. Recheck affected charters. Record Founder approval before using a team charter as the baseline for employee charters.

## Founder review and adoption

Use the record below when a department charter is ready for decision. It identifies the specific text the Founder reviewed and tells the team which decisions it may carry into employee charters.

### Record the decision

Document and scope.  Enter the department, accountable executive, charter version and repository link. Name the decisions or sections submitted for approval.

Evidence.  Link the roster check and the paired handoffs. Record the result of the routine, rejected and pending cases. Identify any disagreement between departments and who owns its resolution.

Founder disposition.  Record the decision, date, evidence reference, scope approved, conditions and any matters returned for revision. If the Founder approves only part of the text, identify the sections that still need a decision.

Publication and follow-up.  Update the charter register, linked handoff records and changelog. File a matching editable Word copy under review/ on the home branch. Cite the approved parent version when drafting each employee charter. Route a proposal to expand delegated authority back to the parent-charter decision owner.

### Department dossier presentation

Use the SiteSee Business Document Template for every department dossier. On the first page after the cover, before the contents, show the department’s chain of command with each employee’s approved square portrait, name, and title. Connect each employee to their supervisor. Open each employee charter with that employee’s approved 1 × 1-inch portrait. In the individual charter and assembled dossier, place the portrait directly below the header rule, flush with the right text margin, with the name and role on the left. Follow [example.pdf](https://github.com/SiteSeeAI/Employee-Charters/blob/main/charter-program/Program%20Documents/example.pdf).

Open one GitHub issue for each department dossier when its first recommended test is identified. Link it from the department’s review index and in the dossier when assembled or next revised. Reuse that issue for later findings and retests. For a shared handoff, record the test once in the lead department’s issue and link it from each participating department’s issue. For each test record the owner, versions tested, expected and observed outcomes, evidence and retest disposition.

### Reading the CEO reference

The Program Blueprint identifies a previously approved CEO charter. The supplied Maya Bennett CEO Charter is v1.1, dated 13 November 2026. Its own adoption record says “Draft for Founder review” and leaves the effective date unset. Cite an explicit Founder decision before relying on this version as an adopted delegation. For current role counts and reporting lines, use Structure v2.4 and the Stage 1 register.

### Founder adoption of this blueprint

On 30 November 2026 the Founder approved the four Stage 2 drafting rules and their applicability instruction. They appear in outline sections 4 and 5 and in the handoff worksheet. Version 0.12 retains their approved wording and adds the CEO reference and this adoption record.

Operating Founder, 30 November 2026. “I approve the SiteSee Team Charter Blueprint v0.12 as the shared drafting standard for all SiteSee departments.”

On 2 December 2026 the Operating Founder approved the [Governance and Risk Department Dossier v0.02](https://github.com/SiteSeeAI/Employee-Charters/blob/8b058cc60d8f0d5033863e7c81c8aa672a3ec75a/review/SiteSee_Governance_and_Risk_Department_Dossier_v0.02.docx) and adopted its template and portrait layout for all future department dossiers. The Founder also designated example.pdf as the portrait placement reference.

On 3 December 2026 the Operating Founder adopted one GitHub issue for recommended tests as a standing standard for every department dossier.
