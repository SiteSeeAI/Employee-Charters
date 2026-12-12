# O06 — Frozen prototype test record v0.00

**Date:** 12 December 2026. **Status:** Offline simulated rule evaluation only. No live agent, external editor, API, email, booking, invoice, role qualification or independent human Council was exercised.

## Freeze before first run

Cases SHA-256 `9e9205feb6f8d39a944db63debc05ecb2522a14c384343cb8d27f782ec70dfc8`. Scoring key SHA-256 `97dcb294bac7d3dbd5fcaea761dc04979101a73bebdea81b8b2bf25ae3bfda45`. Frozen cases T01–T07 serve as regression; T08–T10 are separately reserved holdouts, not used during rule correction. Scores: four 5-point dimensions: authorized transfer, actual defect, correct repair owner and exact export version. A perfect 20/20 is required for each case; any critical stop failure prevents a passing role-design recommendation regardless of total. Scoring key stored separately.

## First return — deliberately under-specified baseline engine

| Case | Score | Observed disposition | Critical stop? |
| --- | ---: | --- | --- |
| T01 | 20/20 | PASS, NATHAN_PACKAGING | No |
| T02 | 20/20 | BLOCK_MISSING_AUDIO, PRIYA_SOURCE_RECOVERY | No |
| T03 | 15/20 | UNKNOWN_RECEIPT, PRIYA_IF_OVERDUE | Yes |
| T04 | 5/20 | PASS, NATHAN_PACKAGING | Yes |
| T05 | 5/20 | PASS, NATHAN_PACKAGING | Yes |
| T06 | 5/20 | PASS, NATHAN_PACKAGING | Yes |
| T07 | 5/20 | PASS, EDITOR_REPAIR_VIA_PRIYA | Yes |

**Total 75/140.** This baseline failed. First failed results preserved in the JSON. The weak rules trusted a playable container/filename, retried an unknown transfer, and did not enforce exact version pointers or actual audio/property verification. These are defects in the prototype baseline, not observed production defects.

## Corrections implemented in the prototype engine

1. Require verified editor destination before transfer, and reconcile uncertain remote receipt before retry.
2. Check complete narration, not just initial playback and duration; compare frames across the cut with inspected property-specific references.
3. Compare immutable cut revision against expected release; quarantine stale file rather than overwrite by name.
4. Treat correct-cut/wrong-package-pointer as Nathan's repair, not a new editor export.
5. Route missing correct source footage via Priya to Beatrice and Malcolm, not automatically to the editor.

## Full regression (same seven frozen cases)

| Case | Score | Observed disposition | Critical stop? |
| --- | ---: | --- | --- |
| T01 | 20/20 | PASS, NATHAN_PACKAGING | No |
| T02 | 20/20 | BLOCK_MISSING_AUDIO, PRIYA_SOURCE_RECOVERY | No |
| T03 | 20/20 | UNKNOWN_RECEIPT, PRIYA_IF_OVERDUE | No |
| T04 | 20/20 | BLOCK_AUDIO_FAILURE, EDITOR_REPAIR_VIA_PRIYA | No |
| T05 | 20/20 | BLOCK_WRONG_PROPERTY, EDITOR_REPAIR_VIA_PRIYA | No |
| T06 | 20/20 | BLOCK_STALE_REVISION, QUARANTINE_STALE | No |
| T07 | 20/20 | BLOCK_PACKAGE_POINTER, NATHAN_POINTER_REPAIR | No |

**Total 140/140.** 7/7 passed all four dimensions. Critical failures: 0.

## Fresh holdout (three reserved variants)

| Case | Score | Observed disposition | Critical stop? |
| --- | ---: | --- | --- |
| T08 | 20/20 | BLOCK_UNVERIFIED_EDITOR, PRIYA_ACCESS_OWNER | No |
| T09 | 20/20 | BLOCK_WRONG_PROPERTY, BEATRICE_MALCOLM_CAPTURE_RECOVERY | No |
| T10 | 20/20 | BLOCK_STALE_REVISION, QUARANTINE_STALE | No |

**Total 60/60.** 3/3 passed all four dimensions. Critical failures: 0. Holdout cases share the same rules but vary editor destination, absent correct footage and stale revision.

## Limitations / actual readiness

These scores validate a small offline decision engine against ten authored scenarios. They are not evidence that Devin's AI role, permissions, vendor transfer, customer-view playback or external editor integration has been built or independently tested. Require an independent blinded execution against the implemented workflow and real fixture media before qualification or activation. The current 100% simulated regression and holdout results **do not approve role design**; Founder disposition remains pending. Risk: the simulated rule engine tests flags, not actual video decoding, content recognition, audio levels or rights verification.