# Project state — operational index

[STUDIO-UNIT-CALIBRATION-01](MASTER_ROADMAP.md#studio-unit-calibration-01--in_review--2026-12-23): separate confirmed CAD measurement from planner grid/admission. Exact off-grid validated parcel domain can be routed to SITE_NATIVE; unsupported sizes remain measured preview only. Review branch and evidence in roadmap.

Snapshot: **2026-11-16 UTC**. Recheck GitHub before acting; this index is not a second roadmap or a machine authorization policy. Mission status belongs only to [MASTER_ROADMAP](MASTER_ROADMAP.md). Physical/target ownership: [SYSTEM_ARCHITECTURE](SYSTEM_ARCHITECTURE.md); audit and provenance: [ARCH-TREE-01](architecture/ARCH-TREE-01.md).

Product target: see the [single official vision](MASTER_ROADMAP.md#چشمانداز-نهایی-محصول--الزام-هدف-نه-قابلیت-موجود) for Drag & Drop, shared chat/Coordinator, Software Dock, user-approved real Windows application control, canonical model/readback/Undo and reuse-first low-cost delivery. This index records implementation separately from that target.

## Unified laptop test candidate (2026-12-23, IN_REVIEW)
[STUDIO-UNIFIED-ACCEPTANCE-01](MASTER_ROADMAP.md#studio-unified-acceptance-01--in_review--2026-12-23) integrates the exact learned/parcel and ResPlan review branches, adds explicit engine selection and witnessed polygon reference search, and fixes the optional-dependency test failure. See the roadmap for acceptance, CI and limitations. Main remains unchanged until separately authorized; actual user-laptop inference and upstream reference-data installation remain unverified.

## Site-native design candidate (2026-12-23, IN_REVIEW)
[SITE-NATIVE-DESIGN-01](MASTER_ROADMAP.md#site-native-design-01--in_review--2026-12-23) is the screenshot-driven correction: builds independently checked room geometry from the witnessed parcel instead of placing a text-generated vector. Existing model paths remain explicit. Nominal program/area, circulation, exterior window and furniture-fit metrics are concept evidence only. See roadmap for acceptance and deferred capabilities.

## Laptop UX follow-up (2026-12-19, IN_REVIEW)
Main `191f536443e5e8268818d4a0dfbc308659f3e6f0` contains #66. User's local audit established one feasible published source-bound interior-rectangle plan with unit interpretation conditional; reported nine UX defects. [STUDIO-LAPTOP-UX-FIX-01](MASTER_ROADMAP.md#studio-laptop-ux-fix-01--in_review) tracks scoped fixes and CI. Private CAD and screenshots are not included. Direct polygon-native solving, verified physical scale, design quality, shared Coordinator/Repair and live assistant are unproven.

## Metric parcel Studio correction (2026-12-19, IN_REVIEW)
Latest main at mission start: `b595a16edf6382e023c9280a3f7310f567274fcb` includes merged audit/Studio #65. The new [metric parcel mission](MASTER_ROADMAP.md#studio-metric-parcel-01--in_review--2026-12-19) is an isolated review branch. It does not expand public contracts or claim polygon-native planning. User laptop/Drawing2.dwg and official H25 remain untested.

## MFEB audit overlay (2026-12-19; not merged)

[MFEB-AUDIT-01 / PR #65](https://github.com/alirezamizbani/building-ai-studio/pull/65) is a draft evidence overlay on PR64 `855c735f`. It compares pinned main `d3dec605`, PR61 `88aa7138` and PR64 using existing dev controls, not H25. Official benchmark is BLOCKED pending original corpus/hash and daily-run ledger. Refer to [audit usage and limitations](../tools/mfeb_audit/README.md) and [exact head CI](https://github.com/alirezamizbani/building-ai-studio/pull/65/checks). No product design, master or main promotion is implied.

## STUDIO-MERGE-01 checkpoint

Main **64d43b509dc12c27bf5438d8e7279cc3d274a796** now contains squash-merged #31.
[Full main43919681753](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919681753):597/zero skips;
[main Studio43919686562](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919686562)
and Foundation43919589126 passed. Artifact downloaded/hash-checked/re-read.
#32 is reconstructed on that main with identical Windows runtime content; it is
awaiting replay and the expressly authorized squash at this document checkpoint.
[Merge record](studio-merge.md). For final-main SHA/Windows location/acceptance,
consult [live #32](https://github.com/alirezamizbani/building-ai-studio/pull/32)
and its exact SHA's Actions; the dated pre-merge snapshots below are historical.
#25 and other predecessor heads stay unchanged. No feature expansion is authorized.

## Earlier snapshot: implemented scope and pending work

- Main: [`fa6217afca11955cb11fc1c06957a7d14d30e877`](https://github.com/alirezamizbani/building-ai-studio/commit/fa6217afca11955cb11fc1c06957a7d14d30e877), authorized squash of #29 after #30. [Foundation43898846125](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43898846125):538 passed +38 explicit optional skips, Ruff/Schema pass. [Dedicated main acceptance43898898041](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43898898041):**576 passed / zero skips**, three-options/readback/version/Diff/Undo/native negatives passed; artifact independently downloaded/rechecked.
- IN_MAIN:01 contracts/foundation;02 DXF jobs/loopback;03 original DXF upload/view/review;04 bounded extraction/checks;05 bounded canonical model/history;08 bounded deterministic planner and JSON/SVG/DXF export;10 independent plan validation/readback. All broader AI, learning, site/BIM/structural/app integration targets remain planned. General runtime/Coordinator and real Windows connectors are absent.
- PRODUCT-REVIEW-01 remains NEEDS_DESIGN_REVIEW; north/daylight/windows/furniture/equipment/codes remain UNVERIFIED. Concept engine acceptance is not professional architectural approval.
- IN_PR:PRODUCT-INTEGRATION-01 adds only the opt-in local Studio adapter on `integration/product-integration-01`; see [report](plan-studio.md). It is not yet main or merged.

| Pending PR | Exact branch / head | Review meaning |
|---|---|---|
| [#32](https://github.com/alirezamizbani/building-ai-studio/pull/32) | `product/windows-01` / live head; base #31 | IN_REVIEW; native Windows Job Objects +66 tests and real Chrome; not main or #31; laptop NOT_TESTED |
| [#31](https://github.com/alirezamizbani/building-ai-studio/pull/31) | `integration/product-integration-01` / live PR head | IN_REVIEW; real local Studio/readback21 API cases; full597 zero-skip tests; interactive edit/Undo DEFERRED |
| [#12](https://github.com/alirezamizbani/building-ai-studio/pull/12) | `governance/product-tree-mission-gate` / `c3502534` | Governance proposal, stale phase locks; not active policy |
| [#25](https://github.com/alirezamizbani/building-ai-studio/pull/25) | `wp03-03-mvp-drawing-assistant` / `e2c3ba43` | Local assistant/Windows/Chrome software checks pass; user acceptance unresolved |
| [#26](https://github.com/alirezamizbani/building-ai-studio/pull/26) | `docs/ten-part-connection-first-roadmap-2026-11-13` / `e371d2a1` | Draft vision/roadmap proposal; reconcile overlapping docs |
| [#27](https://github.com/alirezamizbani/building-ai-studio/pull/27) | `spike/hywe-headless-bridge` / `2954647a` | HYWE connection PASS, geometry LIMITED; isolated research |
| [#28](https://github.com/alirezamizbani/building-ai-studio/pull/28) | `spike/hywe-plan-geometry` / `ab6b48c9` | Base is #27 branch; native-plan engine UNSUITABLE under tested constraints |

The five predecessor PRs (#12/#25–#28) and new #31 above are OPEN at delivery; the five predecessor heads are unchanged from preflight. #30 and now #29 are MERGED. PR #25 is still unresolved/dirty; no code or documentation from it was copied wholesale. Main planner acceptance is576 zero-skip tests; integration full acceptance is597 tests/zero skips; selected21 API cases are included, not added twice. [Actual Studio/browser artifacts](plan-studio.md#verified-integration-acceptance--pr-31).

## Tested knowledge and effective decisions

- HYWE .NET 10 headless JSON bridge is real; native rendering is not validated CAD. Point-only contacts, under-allocation and upper-level boundary defects make HYWE unsuitable as the required standalone plan engine at the tested pin. Diagnostic polygons are not accepted repaired native plans. Retain evidence; no required HYWE dependency. [ADR 004](decisions/004-hywe-research-boundary.md).
- PR #29 chooses optional OR-Tools + Shapely with existing ezdxf for an explicit one-storey 10×8 m Brief, three topology families, real area/access/DXF checks. It does not establish general architecture quality or code compliance. FloorPlan6 AGPL and Concept's PyMuPDF AGPL/commercial path remain isolated evaluations. [ADR 003](decisions/003-bounded-plan-engine.md).
- One product, ten modules, one canonical model, one shared chat/Coordinator; AI proposes, deterministic tools compute, 10 verifies. Runtime and Windows application connectors remain planned. [ADR 001](decisions/001-modular-monolith.md), [ADR 005](decisions/005-shared-coordinator.md).
- Actions runs bounded batch jobs/tests and publishes artifacts; it is not a persistent chat server or Windows control bridge. [ADR 002](decisions/002-actions-batch-execution.md).

## Active mission and next permitted action

**STUDIO-MERGE-01**: user authorized only sequential #31/#32 squash merges. #31 merged and its exact main accepted. Rebuild #32 on accepted main, repeat Windows/Linux/browser acceptance, merge only if all pass, then repeat current-main acceptance and stop. Any CI failure or unexpected conflict stops work. [Checkpoint/proofs](studio-merge.md). NEEDS_DESIGN_REVIEW, UNVERIFIED inputs and interactive Undo DEFERRED remain. Personal laptop NOT_TESTED.

After this authorized merge mission, stop. Personal laptop validation is separate; no additional PR merge, new feature or next mission is authorized.

Unresolved: #12 stale governance policy; #25 usability acceptance; #26 competing document updates; shared README/roadmap conflicts across #25–#29 and this mission; legal review before FloorPlan6/PDF adoption; durable project storage/auth/access budgets; general architectural rules/site/BIM/structural baselines and licensed Windows test environments. See the audit's conflict table. No tested Revit 2024/AutoCAD/ETABS/SAFE connector is asserted.

[Final review and actual independent no-history recovery (7/7)](architecture/ARCH-TREE-01-FINAL-REVIEW.md) historically records the tested commit, live GitHub answers, defects corrected and context-isolation limits.

## Exact restart procedure for the next mission

1. Read this index, README, official roadmap, boundaries, SYSTEM_ARCHITECTURE and relevant ADRs; record the requested Mission-ID and acceptance scope.
2. Inspect `git status --short`; fetch without touching existing work, verify main SHA and latest Foundation CI through GitHub. Re-list all open PRs, their base/head and successful/failed checks; do not reuse this snapshot as authorization.
3. Read #29 review/merge state and #25 user-acceptance evidence. Recheck live merge/review state; #29 is accepted in main only for its bounded concept scope. A green workflow alone does not approve architectural quality.
4. For any newly authorized mission after verifying main and accepted prerequisites, create its own branch from the then-current main. Confirm `building_model/`, planner optional extra and validation ports are actually present; do not cherry-pick an unapproved stack.
5. Scope only a Studio adapter: 03 view → controlled 02 job/API → existing 05/08 model/engine → existing independent 10 checks. Preserve public 1.0.0, existing imports, explicit Brief, artifact IDs/version references and no-network deterministic generation. Reuse ports instead of rewriting the engine or building an AI brain.
6. Define end-to-end acceptance before edits: submit explicit Brief, inspect accepted model/SVG, download DXF/JSON/reports, preserve existing independent readback and version/Undo behavior, show INFEASIBLE without fake output; set bounded test/resource budgets. Verify the chosen UI base separately.
7. Run required tests/Ruff/schema and document actual CI/artifacts; update the same mission ledger and state index, open a review PR and stop. No automatic merge or Windows/paid-service action is implied.

[Current PR #29 reconciliation evidence](plan-mvp/reconciliation.md) tracks its base, exact runs, actual test count, zero-skip acceptance, native UNKNOWN and downloaded output verification.


STUDIO-INLINE-DXF-01: IN_REVIEW on `fix/studio-inline-dxf-upload`; see [official roadmap](MASTER_ROADMAP.md). Browser CI and local acceptance pending; not main.


STUDIO-WORKBENCH-01: IN_REVIEW on `feature/studio-workbench-01`, based on PR50; see [roadmap](MASTER_ROADMAP.md). No main merge; acceptance pending.


STUDIO-UNIVERSAL-INPUT-01 IN_REVIEW, branch `feature/studio-universal-input-01`; [roadmap](MASTER_ROADMAP.md). Integration of advanced brain branch remains blocked by failed CI; only existing planner connected.


STUDIO-UX-V2-01 IN_REVIEW on `feature/studio-ux-v2-01`; [UX contract](architecture/UX-ARCHITECTURE-V2.md). Acceptance pending; advanced brain remains separate.


BRAIN-STUDIO-INTEGRATION-01 IN_REVIEW on `feature/brain-studio-integration-01`. No main merge, no complete brain claim; see roadmap and research note.


STUDIO-SITE-BOUND-DESIGN-01 IN_REVIEW on `feature/studio-site-bound-design-01`; no main merge. See roadmap.


STUDIO-INTERACTIVE-ARCHITECT-01 IN_REVIEW on `feature/studio-interactive-architect-01`; no main merge. See roadmap; local model execution unverified.

STUDIO-DWG-SIMPLE-01 IN_REVIEW — شاخهٔ مستقل از PR63؛ خواننده محلی DWG و نمای ساده با دسترسی به ابزارهای قبلی. [نقشه راه](MASTER_ROADMAP.md#studio-dwg-simple-01--in_review)؛ PR64: نمایش DWG در لپ‌تاپ تأیید شد؛ اصلاح واحد و اتصال مرز به حل‌گر در پیگیری جدید، ۶۸۳ آزمون محلی موفق، CI اصلاح جدید و آزمون Drawing1.dwg کاربر هنوز لازم‌اند. بدون ادغام main.




MFEB-RUNTIME-RECOVERY-01 slice A — IN_REVIEW on `feature/mfeb-runtime-recovery-01`; variable building footprint inside witnessed envelope, preserved raw parcel CAD layer, technical drafting annotations and entry diagnostics. Derived from user's tested PR67; [roadmap](MASTER_ROADMAP.md#mfeb-runtime-recovery-01--slice-a--in_review). Exact CI and personal laptop acceptance pending; direct irregular-room solving, general Coordinator, trained ML and professional review unproven.

MFEB-POLYGON-SIMPLE-01 — IN_REVIEW on `feature/mfeb-polygon-simple-01` (dependent PR #68). Full parcel geometry in detailed-plan solver, including slightly sloped southern boundaries, independently checked native CAD, auto-admission and reduced UI on witnessed polygon sites. Private archived geometry produced three accepted concept plans; 93 targeted tests passed, live browser/Windows acceptance pending. See [roadmap](MASTER_ROADMAP.md#mfeb-polygon-simple-01--in_review). Not arbitrary polygonal room generation or professional/regulatory approval.

## Learned CAD follow-up (2026-12-19, IN_REVIEW)
[MFEB-LEARNED-CAD-01](MASTER_ROADMAP.md#mfeb-learned-cad-01--in_review) is a dependent revision of [PR #69](https://github.com/alirezamizbani/building-ai-studio/pull/69), not main. The derived metric CAD screen and local Text2Floorplan provider adapter have focused tests and a readback using an upstream example on archived site evidence. Live weight inference, furniture, site-conditioned generation, code compliance and MFEB Coordinator/Repair remain unverified. See [research and acceptance plan](learned-provider-evaluation.md).

2026-12-20 laptop follow-up: actual Text2Floorplan invocation failed before generation because the allowlisted child environment lacked username variables required by PyTorch's Inductor import. [PR #69](https://github.com/alirezamizbani/building-ai-studio/pull/69) corrects process environment and technical vs geometry failure reporting, with targeted subprocess and Windows CI regression coverage. Downloaded model assets remain unchanged; laptop retest required.

## MFEB repair increment — request and comparison (2026-12-20, IN_REVIEW)
[MFEB-RECOVERY-R01-R02](MASTER_ROADMAP.md#mfeb-recovery-r01-r02--request-driven-learned-comparison-2026-12-20-in_review) extends PR #69 only, not merged into main. Variable supported prompt conditions and optional measurable minimum/target areas, all-attempt comparison, duplicate removal, actual polygon/site-entrance checks, per-option native CAD, indicative door swings and UI choice are implemented. The available local snapshot passed 117 tests including five learned-route tests using authored vectors; this is not proof of pretrained inference. [Current CI](https://github.com/alirezamizbani/building-ai-studio/pull/69/checks). New live inference on Drawing2.dwg, a truly boundary-conditioned model, furniture, complete Coordinator and professional/code acceptance remain outstanding. H25 frozen, not run; no new model weights or dependencies.
