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

## Verified renewed GitHub acceptance

**MVP_PASS; three options PASS; Undo PASS; ACCEPTANCE_PASS.** [Reconciled implementation Actions 43878770617](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43878770617), commit `6bbc0217d8fe9d555505e4905fe6b8d0199b3b01`, based on main `bd1b2b2`: **576 passed in 21.78s, zero skipped/errors/failures**, Ruff and Schema successful. The actual pipeline also passed repeat generation, native INFEASIBLE/UNKNOWN CLI2/no-geometry checks, strict independent artifact readback and isolated upstream comparison/tests. The default Foundation job still reports its 38 optional skips explicitly and is not the planner acceptance gate.

[Download new artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43878770617/artifacts/14230962302), 1,821,178 bytes, retained until 2026-11-23. Extract and open `product/index.html`; JSON/SVG/DXF/HTML, areas/access, independent checks, comparison, real changed/restored versions, Diff/ChangeSet, repeat, both negative cases, zero-skip JUnit and stdout/stderr are included. `acceptance.json` records all strict gates. ZIP SHA256 **c8683d290975597e1f811bf494ffcf254b80aaf7f2a2cb5e9c09669fc23446a8** was matched to GitHub's artifact digest after actual download.

The downloaded archive was independently rechecked locally using `tools/plan_acceptance.py`'s `check` function without changing the archive: all ten original/repeated model/DXF pairs passed geometry/CAD verification, actual area/access schedules and stored reports agreed, every manifest hash/HTML reference matched, Diff applied and Undo restored the exact original model/SVG, and native UNKNOWN was distinct from infeasibility with no fabricated files. The five model/SVG pairs also matched the previous accepted CI output byte-for-byte, demonstrating the preserved engine geometry. [Provenance and recheck](evidence/reconciliation-ci-verification.json) · [Actual product run](evidence/reconciliation-ci-run.json) · [Actual test stdout](evidence/reconciliation-ci-tests.stdout).

Product generation observed **0.464s / 152,024 KiB peak process RSS**, user/system CPU 0.526/0.035s. These exclude setup/tests/comparison and do not represent total runner memory or billing. Existing eight-minute standard-runner limit and bounded CPU/memory/solver/thread settings are retained.

No PR was merged. The only branch updated is `mvp/plan-01`; no UI, new AI, solver constraints or engine scope was added. Current review remains on [PR #29](https://github.com/alirezamizbani/building-ai-studio/pull/29); latest-head checks may rerun for this evidence-only commit. The mission ends at this acceptance/review delivery.
