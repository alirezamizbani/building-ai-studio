# Project state — operational index

Snapshot: **2026-11-16 UTC**. Recheck GitHub before acting; this index is not a second roadmap or a machine authorization policy. Mission status belongs only to [MASTER_ROADMAP](MASTER_ROADMAP.md). Physical/target ownership: [SYSTEM_ARCHITECTURE](SYSTEM_ARCHITECTURE.md); audit and provenance: [ARCH-TREE-01](architecture/ARCH-TREE-01.md).

Product target: see the [single official vision](MASTER_ROADMAP.md#چشمانداز-نهایی-محصول--الزام-هدف-نه-قابلیت-موجود) for Drag & Drop, shared chat/Coordinator, Software Dock, user-approved real Windows application control, canonical model/readback/Undo and reuse-first low-cost delivery. This index records implementation separately from that target.

## Main, implemented scope and pending work

- Main: [`bd1b2b2b1f4e2ffad463381197673abdc9f33614`](https://github.com/alirezamizbani/building-ai-studio/commit/bd1b2b2b1f4e2ffad463381197673abdc9f33614), Squash merge of #30 after explicit user authorization. [Foundation CI 43874328827](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43874328827) successful: **538 tests**, Ruff and 2 Schema catalogs / 17 models. Architecture/knowledge documents are now IN_MAIN; runtime scope is unchanged from 3416e184.
- IN_MAIN: 01 contracts/foundation; 02 bounded DXF jobs and loopback HTTP gateway; 03 local upload/preview/review; 04 bounded DXF geometry/raw evidence/transforms/dimensions/column candidate checks. This is not a general CAD editor, AI chat, or engineering certification.
- No executable canonical model, plan generator, general Agent Runtime, learning engine or structural solver in main. 10 has evidence contracts in 01 and drawing-specific candidate checks in 04; a separate independent plan verifier is **IN_PR** only.

| Pending PR | Exact branch / head | Review meaning |
|---|---|---|
| [#12](https://github.com/alirezamizbani/building-ai-studio/pull/12) | `governance/product-tree-mission-gate` / `c3502534` | Governance proposal, stale phase locks; not active policy |
| [#25](https://github.com/alirezamizbani/building-ai-studio/pull/25) | `wp03-03-mvp-drawing-assistant` / `e2c3ba43` | Local assistant/Windows/Chrome software checks pass; user acceptance unresolved |
| [#26](https://github.com/alirezamizbani/building-ai-studio/pull/26) | `docs/ten-part-connection-first-roadmap-2026-11-13` / `e371d2a1` | Draft vision/roadmap proposal; reconcile overlapping docs |
| [#27](https://github.com/alirezamizbani/building-ai-studio/pull/27) | `spike/hywe-headless-bridge` / `2954647a` | HYWE connection PASS, geometry LIMITED; isolated research |
| [#28](https://github.com/alirezamizbani/building-ai-studio/pull/28) | `spike/hywe-plan-geometry` / `ab6b48c9` | Base is #27 branch; native-plan engine UNSUITABLE under tested constraints |
| [#29](https://github.com/alirezamizbani/building-ai-studio/pull/29) | `mvp/plan-01` / live head in PR #29 (95c86297 before reconciliation) | Bounded MVP_PASS; three options PASS / Undo PASS; unmerged |

The six PRs in this table remain OPEN and unmerged at reconciliation preflight. #30 is now MERGED; the earlier independent recovery correctly observed seven open PRs before that merge. CI links and exact full heads are in the audit. PR #29 originally had 568 tests; reconciliation now has **576** with the locked planner extra and zero skips in its dedicated acceptance run, not a new main baseline. Default Foundation reports 538 passed + 38 optional skips explicitly; that is not equivalent to executing those 38. #27/#28 have their own distinct test environments.

## Tested knowledge and effective decisions

- HYWE .NET 10 headless JSON bridge is real; native rendering is not validated CAD. Point-only contacts, under-allocation and upper-level boundary defects make HYWE unsuitable as the required standalone plan engine at the tested pin. Diagnostic polygons are not accepted repaired native plans. Retain evidence; no required HYWE dependency. [ADR 004](decisions/004-hywe-research-boundary.md).
- PR #29 chooses optional OR-Tools + Shapely with existing ezdxf for an explicit one-storey 10×8 m Brief, three topology families, real area/access/DXF checks. It does not establish general architecture quality or code compliance. FloorPlan6 AGPL and Concept's PyMuPDF AGPL/commercial path remain isolated evaluations. [ADR 003](decisions/003-bounded-plan-engine.md).
- One product, ten modules, one canonical model, one shared chat/Coordinator; AI proposes, deterministic tools compute, 10 verifies. Runtime and Windows application connectors remain planned. [ADR 001](decisions/001-modular-monolith.md), [ADR 005](decisions/005-shared-coordinator.md).
- Actions runs bounded batch jobs/tests and publishes artifacts; it is not a persistent chat server or Windows control bridge. [ADR 002](decisions/002-actions-batch-execution.md).

## Active mission and next permitted action

**PRODUCT-REVIEW-01**: independent spatial desk review of the three actual #29 candidates, not acceptance by previous software tests. Only report data/visuals/tooling and bounded artifact publication are added to #29; no solver/model/exporter/verifier/public-contract changes. Record strengths/concerns and UNVERIFIED inputs, preserve all accepted source bytes and stop after review delivery. No merge, design change, new UI or next mission is authorized. [Visual report](product-review/README.md).

Next priority **after human acceptance and merge of #29**: a separately scoped adapter exposing accepted model/run/artifact data to Studio; first recheck #25 UI acceptance and choose an accepted UI base. If #29 remains open, the next action is review/reconciliation, not copying its code or claiming the product is in main. Define mission ID and tests in the existing roadmap before implementation; no new sequential ID is invented here.

Unresolved: #12 stale governance policy; #25 usability acceptance; #26 competing document updates; shared README/roadmap conflicts across #25–#29 and this mission; legal review before FloorPlan6/PDF adoption; durable project storage/auth/access budgets; general architectural rules/site/BIM/structural baselines and licensed Windows test environments. See the audit's conflict table. No tested Revit 2024/AutoCAD/ETABS/SAFE connector is asserted.

[Final review and actual independent no-history recovery (7/7)](architecture/ARCH-TREE-01-FINAL-REVIEW.md) historically records the tested commit, live GitHub answers, defects corrected and context-isolation limits.

## Exact restart procedure for the next mission

1. Read this index, README, official roadmap, boundaries, SYSTEM_ARCHITECTURE and relevant ADRs; record the requested Mission-ID and acceptance scope.
2. Inspect `git status --short`; fetch without touching existing work, verify main SHA and latest Foundation CI through GitHub. Re-list all open PRs, their base/head and successful/failed checks; do not reuse this snapshot as authorization.
3. Read #29 review/merge state and #25 user-acceptance evidence. If #29 is still open, report review dependency and do no integration implementation. A green workflow alone does not satisfy that dependency.
4. Once #29 is accepted/merged and a new user-scoped mission exists, create its own branch from the then-current main. Confirm `building_model/`, planner optional extra and validation ports are actually present; do not cherry-pick an unapproved stack.
5. Scope only a Studio adapter: 03 view → controlled 02 job/API → existing 05/08 model/engine → existing independent 10 checks. Preserve public 1.0.0, existing imports, explicit Brief, artifact IDs/version references and no-network deterministic generation. Reuse ports instead of rewriting the engine or building an AI brain.
6. Define end-to-end acceptance before edits: submit explicit Brief, inspect accepted model/SVG, download DXF/JSON/reports, preserve existing independent readback and version/Undo behavior, show INFEASIBLE without fake output; set bounded test/resource budgets. Verify the chosen UI base separately.
7. Run required tests/Ruff/schema and document actual CI/artifacts; update the same mission ledger and state index, open a review PR and stop. No automatic merge or Windows/paid-service action is implied.

[Current PR #29 reconciliation evidence](plan-mvp/reconciliation.md) tracks its base, exact runs, actual test count, zero-skip acceptance, native UNKNOWN and downloaded output verification.
