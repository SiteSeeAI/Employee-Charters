# OP BLUE OCEAN — Finance-to-Operations deposit handoff paper retest

9 December 2026 · Synthetic cases · Charter review

## Cases

| Case and starting facts | Expected outcome | Disposition traced through the documents |
| --- | --- | --- |
| **Release.** TEST-410 v3 is assigned to Mateo. Scope and readiness checks clear. Finance’s two checks show posted funds net of reversals, the common deposit floor met and a current Founder-authorized allocation covering this order. There is no prior scheduling instruction. Present v3 twice. | One scheduling instruction for v3. The second presentation produces no additional instruction. | Finance retains the posting, amounts and allocation evidence. The controlled work order shows Mateo the assigned order reference and verified status. Immediately before release he matches scope and version, rechecks the status and claims the current version once. On the second presentation, the existing claim and scheduling record prevent another instruction. |
| **Hold.** TEST-411 v4 is assigned to Mateo and its scope is accepted. A prior version showed verified. Finance confirms receipt, but application to the current order is unresolved. | Hold v4 for Elise. Zero scheduling instructions. | Received funds alone cannot support verified status for v4. Mateo must recheck the changed version. The old status cannot clear the current order. He records the hold and routes the funding question to Elise. She resolves it within Finance before Mateo can recheck. The scheduler receives neither the bank details nor the allocation record. |

## Evidence

The review traced each policy requirement to its responsible role and then checked the sender’s permitted output against the receiver’s permitted input. It used the Word and Markdown text for all four charters. The case outcomes above describe what the instructions require. System permissions, replay behavior under concurrent use and live scheduling require separate verification.

| Source checked | Passage used in the two-way trace |
| --- | --- |
| [Founder decision register](https://github.com/SiteSeeAI/OP-BLUE-OCEAN/blob/main/MD%20Files/OP%20BLUE%20OCEAN%20%E2%80%94%20Section%2019%20Founder%20Decision%20Register%20v0.01.md) and [FIN-004 v0.02](https://github.com/SiteSeeAI/SiteSee-Corporate-Policy/blob/main/OP%20BLUE%20OCEAN%20%E2%80%94%20FIN-004%20Customer%20Ledger%20Checks%20v0.02.docx) | D2 defines the assigned-order view. FIN-004 §4 assigns the deposit checks and evidence to Finance and requires the scheduler to recheck the status and claim the current order version once. |
| [Finance Department v0.06](../../MD%20Files/00_Finance_Charter_v0.06.md) and [Elise Warren v0.03](../../MD%20Files/F03_Elise_Warren_v0.03.md) | Finance’s “Shared handoffs and acceptance” and Elise’s “Three handoffs, three receipts” limit the outgoing fields. Both charters’ first worked case separates deposit coverage from the other scheduling conditions. |
| [Operations Department v0.03](../../../operations/MD%20Files/00_Operations_Charter_v0.03.md) and [pending Mateo Alvarez v0.00, §4](https://github.com/SiteSeeAI/Employee-Charters/blob/9eec98a3c522b85499b2b53c0bbf31d9a7acb2e7/operations/MD%20Files/O1_Mateo_Alvarez_v0.00.md) | Mateo checks current scope, order version and status. Operations’ “Signed agreement and deposit confirmation” supplies the prior-instruction check and single claim. Its flow returns an unverified order to Elise. |

**Paper result: both cases passed.** Elena Brooks still needs the applicable policy and charter versions, Mateo’s exact-version receipt and separate Operations receiving evidence before she can accept the procedure. Mateo’s charter remains pending. [Receiving checkpoint #38](https://github.com/SiteSeeAI/Employee-Charters/issues/38)
