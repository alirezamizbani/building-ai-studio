# System architecture — physical and target trees

Current live checkpoint (2026-11-17): main `d3dec605` contains accepted #31 Studio and #32 native Windows confinement; older IN_PR labels for those two below are historical. MASTER-ARCH-01 remains **IN_PR** on `product/master-arch-01`:04 `drawing/site_boundary.py` →05 `building_model/site_session.py` (adapter to existing canonical Brief) →02 `gateway/site_service.py` / existing PlanService →08 unchanged solver/export →10 `verification/site_plan.py` plus unchanged plan/DXF checks →03 `frontend/site.js` / existing model views. No eleventh module, alternative building model or domain-specific06 was added. See [current state](PROJECT_STATE.md#current-checkpoint--master-arch-01-2026-11-17-utc) and [bounded evidence](master-arch-01/report.md).

Companion to [ownership boundaries](architecture-boundaries.md), not a competing roadmap. Status vocabulary here describes capability location: **IN_MAIN**, **IN_PR**, **PLANNED**, **BLOCKED**, **REJECTED**. It does not replace mission states such as IN_REVIEW/DONE in [MASTER_ROADMAP](MASTER_ROADMAP.md). Historical runtime-tree snapshot `3416e184`; current main `fa6217a` includes #30 knowledge documents and merged bounded #29 planner/model/verification. Original PR heads and complete tracked source tree: [AS_IS audit](architecture/ARCH-TREE-01.md).

## Product intent and runtime boundary

The [official product vision](MASTER_ROADMAP.md#چشمانداز-نهایی-محصول--الزام-هدف-نه-قابلیت-موجود) is normative: one engineering desktop/workspace with Drag & Drop, one central chat/Coordinator and a Software Dock for **Revit 2024, AutoCAD, ETABS and SAFE**. User-approved real application control, visible results/readback and versioned reversible changes are future acceptance requirements, not existing connections. 03 owns Dock/chat UI, 06 the shared generic Coordinator, 02 the authorized local bridge/transport and 08/09 the specialist adapters; 05 remains canonical and 10 verifies independently. Switching apps preserves the same conversation/project/version/permissions. Reuse-first licensed tools and bounded Actions jobs keep implementation cost controlled; no extra module or folder is introduced.

## AS_IS

```text
building-ai-studio/                         IN_MAIN, one repository
├── AGENTS.md / README.md                   IN_MAIN instructions and entry
├── pyproject.toml / uv.lock                IN_MAIN Python 3.12, ezdxf, Pydantic
├── src/building_ai/
│   ├── foundation/                        IN_MAIN 01 SI/identity/time/version
│   ├── contracts/                         IN_MAIN 01 public data contracts
│   └── drawing/                           IN_MAIN 04 extraction/candidate checks
├── gateway/                               IN_MAIN 02 jobs, DXF input, local HTTP
│   └── fixtures/                          IN_MAIN bounded public DXF/settings
├── frontend/                              IN_MAIN 03 HTML/JS/CSS local viewer
├── schemas/foundation/1.0.0/               IN_MAIN 01 two Schema catalogs
├── tests/                                 IN_MAIN 538 baseline tests
├── .github/workflows/                     IN_MAIN 02 ten bounded workflows
└── docs/                                  IN_MAIN historical docs/official roadmap
```

Merged IN_MAIN through #30 at bd1b2b2: PROJECT_STATE, SYSTEM_ARCHITECTURE, audit/Actions review and five ADRs; edits to existing instructions/docs. No runtime directories were added or imports moved. #29 was IN_PR at reconciliation and is now merged; see current snapshot below.

```text
Separate unmerged branches (NOT part of main above)
#12: governance docs + project-state.json + mission gate       IN_PR
#25: frontend/studio*, frontend/cad/, drawing_assistant.py,
     Windows packaging/browser scripts                        IN_PR
#26: vision/Revit execution proposal docs                      IN_PR
#27: spikes/hywe/, runner and workflow                         IN_PR research
#28: spikes/hywe_geometry/, isolated lock and workflow          IN_PR, base #27
#29: src/building_ai/{building_model,design,exporters,
                      verification}/                          IN_PR
     fixtures/plan_mvp/, tools/plan_eval/, docs/plan-mvp/,
     optional plan extra + dedicated workflow                 IN_PR
```

No `application/`, `integrations/`, `desktop_bridge/`, `gateway/api/`, `gateway/persistence/`, `benchmarks/`, `agents/`, `providers/`, `learning/` or `structural/` exists in snapshot main. `gateway/dxf_web_app.py` already supplies a bounded loopback interface; this is not the planned multi-user gateway.

## TO_BE — ownership, dependency and acceptance

Target logical tree, **not instructions to create directories now**. 01–10 numbering and existing import paths stay unchanged. Current status is per capability, not an assertion an entire module is complete.

| Module / target location | Current location status | Responsibility and allowed dependency |
|---|---|---|
| 01 Foundation & Contracts: existing `foundation/`, `contracts/`, `schemas/` | IN_MAIN | SI/identity/immutable public 1.0.0 data; no UI/provider/tool dependency |
| 02 Gateway & Infrastructure: existing `gateway/`, workflows; later bounded API/storage/desktop transport | IN_MAIN partial; extensions PLANNED | Product Job coordination, security, retention/access; consumes 01 and specialized module interfaces, no duplicate solving |
| 03 Studio UI: existing `frontend/`, #25 proposal | IN_MAIN partial / IN_PR | One workspace, drag/drop, one central chat; calls controlled 02 interfaces; no geometry authority in SVG |
| 04 Drawing Intelligence: existing `drawing/` | IN_MAIN partial | Extract/measure with provenance; depends on 01; advanced semantics PLANNED, feeds 05 |
| 05 Canonical Building Model: `building_model/` from #29 | IN_MAIN bounded; general model PLANNED | Project/Site/Floor/Space/Boundary/Adjacency/Access, stable IDs, versions/ChangeSet; depends on 01, not solvers/providers/UI |
| 06 Agent Runtime: target `agents/`, `providers/` | PLANNED | Generic Coordinator, budget/retry/state/tool dispatch; depends on 01 and 02 execution ports, domain tools supplied externally |
| 07 Learning & Evaluation: target `learning/` | PLANNED | Feedback/data versions/controlled learning; consumes 01 provenance, 03 feedback, 06 traces, independent 10 evaluation |
| 08 Design Factory: `design/`, `exporters/` from #29 | IN_MAIN bounded plan; general CAD/BIM PLANNED | Replaceable deterministic generation and CAD/BIM adapters, model 05 → files; depends on 01/05, not on UI/LLM |
| 09 Structural Engineering: target `structural/` | PLANNED | Analytical model, validated solver adapters and design checks; depends on 01/05, independently checked by 10 |
| 10 Independent Verification: `verification/` from #29 | IN_MAIN bounded; broad engineering PLANNED | Recompute geometry/access/area, independently re-read files; depends on 01/05 and format libraries, not generator's claimed correctness |
| HYWE mandatory native plan engine | REJECTED for tested pin/scope | Research branch retained, no prerequisite for 05/08 |
| Revit 2024/AutoCAD/ETABS/SAFE live operation | BLOCKED for actual execution proof | Requires authorized licensed Windows installation, API/SDK/version mapping, capability/consent boundaries and independent round-trip fixtures; not implemented |

Product flow: `03 → controlled 02 workflow → 04 input and/or 08 generator → 05 canonical data → 08 export → 10 independent checks → 02 artifacts → 03`. This is a runtime/data-flow diagram, **not** a Python import graph: 05 is authoritative data, 08 may construct a 05 value and 10 reads it. 06 can propose/tool-call within this flow but cannot bypass deterministic gates; 07 never promotes a learned change without independent evaluation and review.

## Layer decisions

| Proposed layer | Decision now | Future trigger and ownership |
|---|---|---|
| `application/` | No new package; reuse 02 Job coordination | If several accepted workflows need common orchestration, add a small application service under 02 with typed inputs/results. PR #29's `design/plan_job.py` is an existing CLI composition root to review for an adapter, not move in this mission |
| `integrations/` | No global catch-all | Put each thin adapter with its owner (06 provider/tool port, 08 CAD/BIM, 09 structural); extract shared 02 transport only after real duplication. License/version/capability checks precede adoption |
| `desktop_bridge/` | No directory now; execution BLOCKED | 02 owns local Windows transport, allowlisted commands/consent/process isolation; 08/09 own application semantics. Add only with an authorized runnable connector fixture; a Windows portable UI is not this bridge |
| `gateway/api/` | Use existing loopback handler; no new API framework | After accepted model/UI adapter needs routes, add controlled API beneath existing 02 gateway with explicit access/file limits; preserve current imports |
| `gateway/persistence/` | PLANNED; no empty folder/database | Implement only with project/version storage retention, isolation and migration requirements; canonical revision data remains owned by 05 |
| `benchmarks/` | Use existing tests/fixtures and isolated PR evidence | Add a versioned benchmark corpus only for a defined 07/10 quality metric, licensed datasets, baselines and resource budget; avoid repeating `tools/plan_eval/` from #29 |

Reuse → configure → thin adapter → custom implementation. A library's popularity or successful build is not architectural, engineering or licensing acceptance. No global adapter layer overrides module ownership. [ADR index](decisions/001-modular-monolith.md) · [Actions review](architecture/ACTIONS_REVIEW.md).

## Current integration snapshot — PRODUCT-INTEGRATION-01

Main fa6217a now includes the bounded05/08/10 model/planner/export/independent verification from merged #29, with576 zero-skip main acceptance. The earlier AS_IS tree above is historical. New `gateway/plan_service.py` and `plan_worker.py` (02), opt-in routes in the existing gateway (02), `frontend/plan.*` (03), API/resource tests and browser acceptance are **IN_PR**, not additional modules or a second Coordinator.05/08/10 source APIs are reused unchanged. No global application/integration layer, new framework, provider or permanent server was added. Interactive edit/Undo, durable storage and Windows confinement remain DEFERRED. [Current source-of-state](PROJECT_STATE.md) · [adapter boundaries/evidence](plan-studio.md).

## Dependent Windows proposal — PRODUCT-WINDOWS-01

[PR #32](https://github.com/alirezamizbani/building-ai-studio/pull/32), base #31,
adds02 native process confinement in existing `gateway/` and01 OS usage measurement
in `foundation/`; no new architecture layer. Status **IN_PR**, absent from main
and from unchanged #31. The preceding DEFERRED Windows statements describe the
integration baseline. [Actual limits, tests and Windows evidence](plan-windows.md)
are the current authority for this dependent proposal. Application control/EXE,
interactive Undo and general AI remain deferred; testing Windows Server2022 does
not establish Windows10/11 laptop acceptance.

## STUDIO-MERGE-01 location checkpoint

#31 is IN_MAIN at64d43b5 with exact-main acceptance597/zero skips and real Studio
browser/readback. #32's Windows-only delta is rebuilt onto that main, preserving
all runtime content and ownership. Its IN_PR/IN_MAIN transition is controlled by
[the authorized #32 merge and current-main acceptance](https://github.com/alirezamizbani/building-ai-studio/pull/32).
[Checkpoint/evidence](studio-merge.md). Earlier IN_PR statements are dated snapshots.
No new layer, solver, model, public contract or application connector is added.
