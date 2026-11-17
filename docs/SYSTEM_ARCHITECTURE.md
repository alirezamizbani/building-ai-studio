# System architecture — physical and target trees

Companion to [ownership boundaries](architecture-boundaries.md), not a competing roadmap. Status vocabulary here describes capability location: **IN_MAIN**, **IN_PR**, **PLANNED**, **BLOCKED**, **REJECTED**. It does not replace mission states such as IN_REVIEW/DONE in [MASTER_ROADMAP](MASTER_ROADMAP.md). Current main at ARCH-01: `d3dec60599a558304c089347352204d129c878fd`, including #29 bounded model/engine, #30 knowledge, #31 Studio and #32 native Windows confinement. [Exact-main tests and actual artifacts](https://github.com/alirezamizbani/building-ai-studio/pull/32). Historical3416e184 audit: [ARCH-TREE-01](architecture/ARCH-TREE-01.md).

## Product intent and runtime boundary

The [official product vision](MASTER_ROADMAP.md#چشمانداز-نهایی-محصول--الزام-هدف-نه-قابلیت-موجود) is normative: one engineering desktop/workspace with Drag & Drop, one central chat/Coordinator and a Software Dock for **Revit 2024, AutoCAD, ETABS and SAFE**. User-approved real application control, visible results/readback and versioned reversible changes are future acceptance requirements, not existing connections. 03 owns Dock/chat UI, 06 the shared generic Coordinator, 02 the authorized local bridge/transport and 08/09 the specialist adapters; 05 remains canonical and 10 verifies independently. Switching apps preserves the same conversation/project/version/permissions. Reuse-first licensed tools and bounded Actions jobs keep implementation cost controlled; no extra module or folder is introduced.

## AS_IS

```text
building-ai-studio/                         IN_MAIN, one product/repository
├── AGENTS.md / README.md                   IN_MAIN development rules/entry
├── pyproject.toml / uv.lock                IN_MAIN Python3.12, optional plan extra
├── src/building_ai/
│   ├── foundation/ + contracts/           IN_MAIN 01 units/identity/public1.0.0
│   ├── drawing/                          IN_MAIN 04 bounded DXF analysis
│   ├── building_model/                   IN_MAIN 05 bounded canonical model/history
│   ├── design/ + exporters/              IN_MAIN 08 bounded solver/SVG/DXF
│   └── verification/                     IN_MAIN 10 independent geometry/readback
├── gateway/                               IN_MAIN 02 DXF/plan jobs/loopback/OS limits
├── frontend/                              IN_MAIN 03 original DXF + opt-in plan Studio
├── schemas/foundation/1.0.0/               IN_MAIN 01 two catalogs/17 models
├── fixtures/ + tests/                     IN_MAIN full plan-extra598; Windows66 selected
├── .github/workflows/                     IN_MAIN bounded CI/artifacts
└── docs/                                  IN_MAIN single roadmap/state/ADRs/evidence
```

Main includes both Studio and Windows; these do not establish real Windows application control. The old audit's IN_PR snapshots for #29/#31/#32 are historical and superseded by the actual main above.

Unmerged proposals: #12 governance, #25 assistant/Windows packaging, #26 vision, #27 HYWE research, #28 geometry research (base #27), #33 site/Brief/parking/BIM and #34 development-role TOMLs. Their code/documents are not main. [Live pending-head index](PROJECT_STATE.md).

No global `application/`, `integrations/`, `desktop_bridge/`, `gateway/api/`, `gateway/persistence/`, `benchmarks/`, `agents/`, `providers/`, `learning/` or `structural/` package is created. Existing gateway coordinates bounded deterministic jobs; generic06 runtime is still PLANNED.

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

REUSE → CONFIGURE → THIN ADAPTER → EXTEND → CUSTOM BUILD. A library's popularity or successful build is not architectural, engineering or licensing acceptance. No global adapter layer overrides module ownership. [ADR index](decisions/001-modular-monolith.md) · [Actions review](architecture/ACTIONS_REVIEW.md).

## ARCH-01 focus and development roles

The [official architecture priority](MASTER_ROADMAP.md#اولویت-معماری--arch-01) is site drawing → staged requirements → verified architectural options/revisions → actual CAD, then multi-storey/units/parking/ramp/core/3D/facade/Revit2024 behind separate acceptance. Structural/electrical/MEP targets remain future; heavy implementation is not active.

The [Codex team](CODEX_TEAM.md) is **IN_PR documentation/work method**, not runtime06 or an eleventh module. Researcher/Designer/Reviewer are the initial sequence; others activate on demand. Shared AGENTS/catalog instructions are the verified fallback for generic Subagent tasks. Native custom-role loading/Cloud profile dispatch is NOT_TESTED; no speculative `.codex/agents` or new agent infrastructure is installed. Historical definitions of the ten README sections remain byte-identical.

Actual Studio/Windows is IN_MAIN for bounded concept generation, process limits and real artifacts. Generic chat/Coordinator, direct design from a site drawing, staged product interview, durable storage, interactive edit/Undo, broader building/BIM and live software control remain PLANNED/DEFERRED or BLOCKED as above. NEEDS_DESIGN_REVIEW and UNVERIFIED inputs remain.
