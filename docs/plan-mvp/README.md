# MVP-PLAN-01 — first executable architectural concept-plan product

The bounded product path is **Brief → CP-SAT dimensions → module-05 building model → independent geometry/access checks → SVG + true-size DXF → independent DXF readback → downloadable HTML/artifacts**. The canonical model is the source; no geometry or area is recovered from an SVG image.

Local outcome: **three accepted geometries/DXFs**, distinct-layout acceptance **PASS**, versioned edit/Undo **PASS**. Verified Actions outcome: **MVP_PASS**, three options **PASS**, Undo **PASS**; local CLI status remains `LOCAL_GEOMETRY_PASS`. This document's Actions evidence section records the verified CI result after execution. Mission remains `IN_REVIEW` until human review/merge.

## Verified preflight and scope

- Started an independent worktree/branch `mvp/plan-01` from latest fetched `main`, **3416e184ae78a61c2fd5cc4a89161998b9dd6943**. [Latest main Foundation CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044) is successful; baseline **538 tests**.
- Read main's `AGENTS.md`, `docs/MASTER_ROADMAP.md`, `docs/architecture-boundaries.md`; preserve all ten Modular Monolith sections and existing mission IDs.
- PRs [12](https://github.com/alirezamizbani/building-ai-studio/pull/12), [25](https://github.com/alirezamizbani/building-ai-studio/pull/25), [26](https://github.com/alirezamizbani/building-ai-studio/pull/26), [27](https://github.com/alirezamizbani/building-ai-studio/pull/27), [28](https://github.com/alirezamizbani/building-ai-studio/pull/28) were checked and remain open/unmerged; #26 is Draft, #28 is based on #27. Their latest Foundation runs were successful: 43309290419, 43419377667, 43442263743, 43838337445 and 43843969898 respectively. No previous PR was merged or modified.
- Technical evidence [SPIKE-HYWE-01](https://github.com/alirezamizbani/building-ai-studio/blob/spike/hywe-headless-bridge/spikes/hywe/README.md) proved connectivity; [SPIKE-HYWE-02](https://github.com/alirezamizbani/building-ai-studio/blob/spike/hywe-plan-geometry/spikes/hywe_geometry/README.md) rejected direct architectural use under area/contact constraints. This product does not copy HYWE, reinterpret its rendered area, or treat point contacts as doors.

This is a one-floor, orthogonal concept generator for the public **10×8 m** experimental envelope. It is neither a general architectural brain nor a building-code approval system. Learning memory, site/environment analysis, multi-floor planning, BIM/IFC, Revit/ETABS and Studio UI integration remain future work; none is removed from the roadmap or built here.

## Actual comparison of the three requested paths

[Engine comparison and license/resource detail](engines.md). The reproducible harness is `tools/plan_eval/`, with a separate locked environment and pinned clean upstream checkouts; logs/native polygons/outputs are published in Actions. It runs no ArchiCAD connection, GUI, model API or private fixture.

| Path | Real execution | Assessment for this MVP |
|---|---|---|
| FloorPlan6, pinned `0f8a1421` | Real M3 apartment solve on 10×8 m; real one-storey-house attempt under a 5s-per-solve budget; independent polygon/overlap checks; 16 selected upstream contract/rule-pack tests | Richer ready planner, but AGPL and Polish defaults are not compatible-by-assumption with this private core. Native programs/budgets differ from the explicit six-space brief. Keep evaluation-only. |
| OR-Tools CP-SAT 9.14.6206 + Shapely 2.1.2 | Real integer dimension/area optimization, then three model-driven product layouts, continuous access check and DXF round trips | **Selected**. Thin new constraint adapter over ready Apache-2.0/BSD geometry tools; explicit constraints and stable shared model; no new AGPL production dependency. |
| Architectural Concept Design, pinned `93c3d79e` | Native JSON check; real five-sheet DXF/PDF/PNG build and 1:1 metre DXF readback; 36 selected geometry/model/rule tests | Useful MIT JSON/rules/drawing engine, but not an automatic Brief-to-layout solver. PDF path uses AGPL PyMuPDF. Evaluated in isolation; product reuses existing MIT ezdxf directly. |

These are **capability probes, not identical-brief or regulated-quality benchmarks**. Native statuses and upstream tests do not qualify a plan against the MVP Brief. All code under `src/building_ai/` is independent of both upstream planner implementations; no FloorPlan6 source is copied or imported there.

## Exact acceptance Brief

Source: [`fixtures/plan_mvp/brief.json`](../../fixtures/plan_mvp/brief.json). All values are experimental test choices, not inferred laws. SI quantities are decimal strings; unsupported/non-finite input is rejected. One rectangular floor, XY metres/Z-up, floor elevation 0, 0.1 m solver grid, **0.2 m external walls / 0.1 m partitions**, **1.2 m clear circulation**, **1.0 m clear openings**, fixed south entry centre **(5.5,0) m**. Site setbacks and real-world street ownership are not asserted.

| Space | Min / target / max m² | Min clear side m | Max aspect |
|---|---|---|---|
| Living | 20 / 24 / 28 | 3.0 | 3 |
| Bedroom A | 10 / 12 / 16 | 2.8 | 2.5 |
| Bedroom B | 10 / 12 / 16 | 2.8 | 2.5 |
| Kitchen | 8 / 10 / 14 | 2.4 | 3 |
| Bathroom | 4 / 5 / 6 | 1.6 | 3 |
| Circulation | 8 / 10 / 18 | 1.2 | 9 |

Targets are soft objectives; min/max/side/aspect/entry/partition constraints are hard. The solver minimizes total absolute area deviation from targets and does not invent area to hit targets. Three explicit search families are tried: horizontal circulation with north bathroom; vertical circulation with south entry into the spine; horizontal circulation with north kitchen and south bathroom. Widths/heights are CP-SAT variables; dimensions/coordinates come from actual solver solutions. Bands and separation constraints create non-overlap by construction; independent checks still verify it.

Each non-circulation space opens to circulation; horizontal families enter via Living, vertical family via Circulation. Tests check real face contacts across a wall strip and a continuous **0.6 m positive-diameter passage probe**, using a conservative eroded free-space union. A **1 m clear exterior approach** is an explicit test assumption solely for access verification; it is not exported as site/room area or a land-ownership claim. No furniture or door swing is modeled.

The illustrative distinctness gate requires at least **3 changed spatial pair relations and 5 m² summed per-space symmetric difference**, using the best match over whole-site reflections and interchangeable bedroom swapping. It measures meaningful geometric variation, not professional architectural merit.

## Common model and ownership

- **05** `building_model/`: immutable `PlanBrief`, `BuildingPlan`, ProjectSpec/SiteSpec, Floor, Space/Boundary, Adjacency/Access, stable ElementRecord/RelationRecord UUIDs, DesignVersion and ChangeSet.
- **08** `design/`: CP-SAT dimension solver and job orchestration; `exporters/`: SVG and ezdxf adapters from the model. Exporter and verifier do not share a geometry-conversion implementation.
- **10** `verification/`: independent polygon/area/width/access/diversity and CAD-readback checks.
- **02** workflow: bounded standard Actions job/artifact publication. HTML is a lightweight output artifact; it does not change main Studio UI or promise a hosted application.

Existing public contracts **ProjectSpec, SiteSpec, ElementRecord, RelationRecord, Point2D and Polygon2D** are reused unchanged. Existing two JSON Schema catalogs for 17 models remain untouched and pass compatibility/regression checks. The application-owned snapshot/Brief format has an explicit `mvp-plan-01.1` discriminator; it is not silently added to or substituted for the Foundation public catalogs. Model geometry references resolve to actual boundaries; orphan/duplicate IDs are rejected. Metres, local XY/Z-up and elevation are explicit.

Stable IDs derive from project UUID plus semantic floor/space/boundary/relation keys, not coordinates. Versions derive from input/family/geometry and parent identity. A real edit raises Bedroom A's minimum/target area to 14 m²; the solver recomputes geometry, validation and DXF. Full immutable before/after snapshots and changed-field Diff are retained; applying/undoing a ChangeSet requires the exact expected model digest. Restored model and SVG equal the original, rather than a regenerated approximation. No database or learning/history service is built.

## Independent acceptance, not producer assertions

For every accepted candidate, the auditor reconstructs geometry from model coordinates and checks:

- Entire permitted site/floor boundary; valid rectangular clear spaces; no room overlap or room/wall overlap.
- Measured GEOS area against exact rational shoelace area, Brief min/max, actual minimum side and aspect.
- Explicit wall material, cut apertures and complete area accounting: **net clear spaces + aperture floor + wall material = 80 m²**. Openings are not counted twice or added to a room to inflate it.
- Positive-length opening contacts on both real wall faces, actual clear width, entry position and graph reachability.
- Continuous physical clearance from the declared outside approach to all room centres. A point contact cannot pass as an aperture or route.
- Independent **DXF re-read**, entity IDs/count, metre units, elevation, per-room polygons/areas, real wall contours and aperture blockage; no audit repairs/errors accepted.
- Spatial diversity after mirror/bedroom-label equivalence; exact repeat model/SVG; version change/restore and stale-change rejection.

Adversarial tests introduce overlap, out-of-bounds geometry, bad area/width, a point-only door, a narrow aperture, missing entry, wrong Brief, orphan IDs, CAD coordinate/unit/elevation/material tampering and impossible constraints. Software pass flags explicitly leave **regulatory approval and professional architectural-quality approval false**. The generator is not the authority declaring its own output acceptable.

If all bounded models are proven INFEASIBLE, the run returns `INFEASIBLE` (CLI exit 2) with no model/SVG/DXF plan. If no model is accepted and all families are INFEASIBLE/UNKNOWN with at least one UNKNOWN, the run returns `UNKNOWN` (CLI exit 2), never a proof of infeasibility. Invalid candidates remain `NOT_ACCEPTED`. The impossibility claim is scoped to these topology families/grid; a separate fixture with a 100 m² Living request within 80 m² proves genuinely impossible input without fabricated coordinates. Invalid CAD is named as rejected evidence and excluded from accepted downloads. Existing output directories are never overwritten, preventing stale plans from masquerading as a new solve.

## Run the product

```bash
uv sync --locked --extra plan
uv run --extra plan building-ai-plan \
  --brief fixtures/plan_mvp/brief.json --output plan-artifacts/product
# Open plan-artifacts/product/index.html; use a NEW output directory for a rerun.
uv run --extra plan pytest -q
uv run --extra plan ruff check .
uv run --extra plan python -m building_ai.contracts.schema_export --check
```

Python 3.12; root `plan` extra pins OR-Tools and Shapely. Existing DXF consumers need not install that extra. Legacy Foundation CI continues its previous suite and skips optional planner tests; the dedicated MVP workflow installs the extra and **really runs all 538 old + 38 planner tests (576 total after reconciliation)**, rather than counting skips as planner acceptance.

The isolated comparison can be reproduced without linking either planner into the product:

```bash
# Clone the two public repositories outside the package, then checkout the exact pins in engines.md.
uv sync --project tools/plan_eval --locked
uv run --project tools/plan_eval --locked python tools/plan_eval/evaluate.py \
  --floorplan6 /path/to/floorplan6 --concept /path/to/architectural-concept-design \
  --output /new/path/engine-comparison
```

[Artifact contents and opening instructions](artifact-guide.md). Each accepted option has `model.json`, `plan.svg`, `plan.dxf`, `areas-access.json`, `validation.json`, `dxf-validation.json`; global output includes comparison, HTML, original/edited Briefs, version snapshots, full Diff/ChangeSet, Undo summary and file manifest with hashes.

Local evidence: **568 tests passed in 23.33s**, Ruff passed, 2 Schema catalogs/17 models verified; all three product solves OPTIMAL, all three GEOMETRY_PASS/DXF_PASS, three-options PASS, Undo PASS. Representative output/evaluation summaries and logs are committed under `evidence/`; authoritative fresh product files are generated by Actions. SVG was CPU-rendered and visually checked. Local Chromium screenshot attempts failed at renderer IPC; no browser-flow acceptance is claimed. HTML/XML and file references are checked separately, and no browser is needed to generate or validate the product.

## Runtime/resource limits and exclusions

Standard `ubuntu-24.04` Actions runner, **8-minute job limit**, CP-SAT **one worker / at most 5s per family**, 120s CPU and **4 GiB virtual-address ceiling per process**, 120s full test timeout, 60s product command timeout, 180s isolated engine evaluation timeout with 90s per native command. BLAS/OMP threads are limited to one; FloorPlan6 probes have affinity capped to two available CPUs. No GUI/ArchiCAD package is installed. Artifact retention: seven days.

`product/run.json` records wall time, actual process peak RSS and CPU; per-engine execution/resource JSON records actual child measurements, status, stdout/stderr and source revision. These measurements exclude dependency setup and do not equal aggregate runner memory or billable duration. A local complete product run with all five CAD exports (three options + edit + restore) took about 1.35s / 122 MiB peak RSS; CI evidence supplies its own actual figures. No payment/monetary estimate is inferred.

No paid API, language-model API, Codespace, GPU, Revit, private drawing or private fixture is used. Network is only GitHub and package setup; the product run itself makes no service calls.

## Next acceptance step

Human review of the three plans/Brief and common-model API, then a separate small Studio adapter consuming run/model/artifact JSON. Expand constraints/family coverage only with independent fixtures and explicit rules. Window/daylight, real setbacks/site analysis, furniture/door swings, privacy/architectural reasoning, structural/services checks, multi-floor access, learning memory, BIM and software connectors remain planned future missions. No automatic merge to main is performed.

![A real model-driven first concept option, not regulatory approval](example-plan.svg)

## Verified Actions evidence

[PR #29](https://github.com/alirezamizbani/building-ai-studio/pull/29) targets main directly. [Successful implementation run 43863930500](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43863930500), source `61f9fa2f089eb53b41fe7a8b1882c31c5c5efe2b`: **568 tests passed in 19.84s**, Ruff and schema checks passed; selected upstream FloorPlan6 16 / Concept 36 tests passed. Foundation CI and DXF inspection also succeeded.

[Download artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43863930500/artifacts/14223903920) (1,739,785 bytes; expires 2026-11-23). Extract and open `product/index.html`; all JSON, SVG, DXF, reports, history, license texts and stdout/stderr are included. ZIP SHA256: `60de327e85df4019131e8f40a6328c763aea8104ff4ea454b5a6b5136ac7ec93`.

Actual product generation: **0.498s**, **152,256 KiB peak process RSS**, CPU user/system **0.524/0.076s**. This excludes installation/tests/comparison and is not total runner consumption or billing. Three native solves were OPTIMAL. All three models/SVGs matched the independent local repeat byte-for-byte; downloaded five model/DXF pairs were independently rechecked, every manifest hash matched, and Undo restored the original model bytes. See [recheck evidence](evidence/ci-verification.json) and [CI product result](evidence/ci-product-run.json).

The isolated CI comparison returned FloorPlan6 apartment FEASIBLE (~6.28s / 163,356 KiB), but its house attempt returned UNKNOWN after the bounded solve (~10.42s / 161,592 KiB), with no rooms. Local successful house attempts are not a reliability claim. Concept native build succeeded (~4.23s / 213,948 KiB); its predefined sample is not acceptance of the common MVP Brief. Exact native outputs/resources are in the artifact and [CI summary](evidence/ci-engine-summary.json). These are capability probes with different native inputs, not an equal-Brief performance benchmark.

No merge was performed. Minimum, three-option and Undo acceptance are separately satisfied for this explicit bounded scenario; regulatory and professional architectural approval remain false.

## Reconciliation acceptance gates

See [current reconciliation report](reconciliation.md). The limited engine/model/geometry/DXF/history code is retained. Only the publication/status path is corrected: actual exported model JSON must round-trip unchanged and SVG must be readable SVG XML before an accepted result; unreadable exports fail with a nonzero command and no successful run report. All-native UNKNOWN and mixed proven-INFEASIBLE/UNKNOWN without an accepted model now have explicit top-level UNKNOWN. A real 1-nanosecond CP-SAT budget fixture exercises the native UNKNOWN path without mocked coordinates.

Minimum `MVP_PASS` still means **at least one** canonical model with independently valid geometry, readable model JSON/SVG and successful DXF readback, generated in the Actions execution context. Three distinct options and Undo have **separate** flags; a minimum pass does not imply either. The dedicated workflow requires all three flags, zero skipped/failed/error JUnit cases across at least the full 576-test suite, two actual product runs, native INFEASIBLE/UNKNOWN no-geometry cases and a fresh disk readback of models/CAD/reports/history/manifest/HTML links. `tools/plan_acceptance.py` writes `acceptance.json` only after those checks pass. A locally set `GITHUB_ACTIONS` variable or an isolated unit-test flag is not proof of GitHub execution: the actual run/commit and downloaded artifact verification remain required evidence.

Default legacy Foundation CI continues to omit the optional planner dependencies and visibly skips 38 planner cases; it is not used as planner acceptance. The dedicated workflow installs the locked extra and rejects **any** skip. Public contracts/imports, solver constraints/topology, geometry generation, model identities/history, exporters and independent geometry/DXF calculations are unchanged.

Renewed after main/#30 reconciliation: [576 tests, zero skips, native UNKNOWN, strict file acceptance and freshly downloaded artifact](reconciliation.md#verified-renewed-github-acceptance); earlier 568-test figures above remain historical evidence, not the current suite count.
