# MVP-PLAN-01 — reconciliation and renewed acceptance

Scope: update existing [PR #29](https://github.com/alirezamizbani/building-ai-studio/pull/29), not a new engine/UI/AI mission. Reconcile former head `95c86297fb6a7334e24e885b95f4bbea62800ab0` with main `bd1b2b2b1f4e2ffad463381197673abdc9f33614` (merged #30, [538-test main CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43874328827)). No other PR is modified or merged.

## Semantic reconciliation

- README: preserve the #30 final product vision, Software Dock, shared chat/Coordinator, user-approved real control, project-memory links and ten owners; retain #29's optional planner CLI and scope/acceptance links. Automatic text merge was reviewed semantically.
- MASTER_ROADMAP: resolve the actual end-of-file conflict by preserving the #30 official vision, dependency/PR reconciliation policy and every historical mission ID, plus #29's original bounded-MVP evidence and future-work boundary. Use one MVP row, not duplicate ledgers. Mark #30 DONE only because it was actually merged with authorized squash; #29 stays IN_REVIEW.
- Refresh PROJECT_STATE/SYSTEM_ARCHITECTURE to distinguish merged knowledge documents in main from still-unmerged planner/model/verification code. Historical audits/ADRs retain their pinned evidence and ownership.
- No solver geometry/constraints, canonical schema, exporter, independent geometry/CAD checker, stable IDs, version history or public 1.0.0 contract/import is rewritten. Acceptance-path corrections and negative tests, if required, are recorded below.

Renewed Actions, downloaded outputs and observed results are recorded after actual execution; earlier MVP_PASS remains historical evidence until that run succeeds.

## Acceptance-path review and bounded corrections

The solver/model/export/geometry/history implementations remain unchanged from the original PR. No dependency or public contract changed. The old status path preserved per-family UNKNOWN but collapsed an all-UNKNOWN run to NOT_ACCEPTED; eight meaningful regression cases now cover real CP-SAT UNKNOWN in three families, an UNKNOWN job under the CI flag, mixed unresolved statuses, minimum-one vs three-option acceptance and two unreadable-SVG cases. The existing corrupt-CAD rejection now also runs under the CI flag. Current total: **538 existing + 38 planner = 576**.

Actual model JSON/SVG readback now precedes successful publication; unreadable output cannot emit an MVP_PASS report. A workflow-level gate independently rereads all five original and five repeated model/DXF pairs, source areas/access/reports, SVG XML, HTML references, Diff/ChangeSet/Undo and every manifest hash. It requires zero skips/errors/failures from JUnit and at least the full current suite. Native INFEASIBLE and 1ns-budget UNKNOWN must both return CLI2 with no fabricated plan. Minimum MVP acceptance remains separate from three-options and Undo; all three are required for this reconciliation's successful workflow. Environment flags alone are not GitHub provenance.

## Local verification before Actions

The reconciled branch actually ran **576 passed in 25.67s**, with zero skipped/error/failure JUnit cases, under 120s CPU / 4GiB virtual-address and one-thread BLAS/OMP bounds. Ruff and both Schema catalogs/17 models passed. 113 local Markdown links and `git diff --check` passed. Historical mission IDs and all ten numbered sections are preserved; AGENTS matches merged main. Git comparison against original PR head 95c86297 confirms unchanged solver, canonical model/history, exporters, independent geometry/DXF calculations, public contracts/schemas and dependency manifests/locks. This local run is not renewed GitHub acceptance; actual CI/artifact results follow below.
