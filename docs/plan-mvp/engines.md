# Executed engine comparison and license boundary

## FloorPlan6

Source: https://github.com/poolpet/floorplan6 at **0f8a1421171f9576db74e5e2dd83a945bbbec412** (2026-09-14). LICENSE is **AGPL-3.0**. The target repository is private and no compatible product licensing/distribution decision is established, so this PR does not copy/import/link FloorPlan6 into `src/` or host it as a product service. Future adoption needs a separate actual compatibility/obligations review; an out-of-process benchmark is not a blanket exemption or license clearance.

Maturity: substantial apartment/house/floor modules, JSON plan contract, furniture and ArchiCAD exporters, rule packs and many tests; also stale/conflicting status documentation and a known xfail around clipped M3 hub adjacency. Native templates/rules have Polish defaults (bathroom caps, distribution, hub policies) and are not silently adopted as the MVP's rules. Full UI/ArchiCAD path needs PyQt5/ArchiCAD/Tapir; our bounded headless evaluation needs only the applicable CPU solver/geometry/rule dependencies and no connection to those applications.

Real calls: `solve_cpsat(M3_standard, analyze_boundary(10×8, entry=(5.5,0)), time_limit_s=5)` and `generate_house(..., num_storeys=1, time_limit_s=5)`. Native rooms/status are captured, independently checked for valid polygons, envelope containment and positive overlaps. Apartment mode produced FEASIBLE output with combined Living+Kitchen, not the separate-kitchen six-space Brief. An early house attempt returned 11 spaces; another bounded attempt returned no layout. Time-limited multi-pass native behavior is recorded as observed, not promoted to deterministic or MVP success. No native unsuccessful result is converted to synthetic geometry.

We ran **16 selected upstream tests** (four plan-JSON/window/wall/door/furniture contract checks and rule-pack loader checks); this is not the full FloorPlan6 regression suite. The ready JSON contract makes a future common-model adapter plausible, but its identity/rule/program semantics still require mapping and independent validation. Editing is possible through native configuration/templates/code; adopting that code or service would retain the licensing question.

Local observed capability cost varied by attempt: apartment about 6–8s / 117–130 MiB process peak, house about 10–11s / 128–133 MiB. Native solver budget is 5s per internal solve, not a promise the whole house pipeline lasts 5s. Actual stdout/resources per attempt and the fresh CI run are the evidence; these are not equal-brief comparisons.

## OR-Tools CP-SAT + Shapely + existing ezdxf — selected

OR-Tools **9.14.6206**, **Apache-2.0**; Shapely **2.1.2**, **BSD-3-Clause**, using GEOS under its own LGPL terms; ezdxf **1.4.5** in the existing lock, **MIT**. No third-party binaries/source are vendored; normal package licenses/notices remain applicable. This choice is not represented as professional design certification.

Maturity: production-quality general constraint, topology and CAD libraries, not a ready architectural designer. A small new adapter is necessary to express the user's actual dimensions/areas/walls/entry semantics; it uses library variables, multiplication/linear constraints, optimization, boolean geometry and CAD I/O instead of rewriting those engines. The independent prototype solved a dimension/area capability fixture with a reserved circulation band; the actual product then generates three different canonical models and validates them. Product CP-SAT solves are typically milliseconds; the complete model/check/export/edit/undo path is about one to two seconds locally with roughly 122–130 MiB process peak. This is a much narrower search than FloorPlan6 and is **not** a fair general planner speed ranking.

Constraints, unit grid and family limitations are explicit in the Brief. There is no opaque area redistribution or clipping to rescue invalid rooms. Clear-space widths/heights are solver outputs; measured areas come from actual polygons. INFEASIBLE/UNKNOWN remain distinct. The source code and tests are small enough to amend one constraint at a time. Model-05 IDs/history are native product data and independent of CP-SAT, Shapely and ezdxf.

Production dependencies are optional under the locked `plan` extra. No network/model/API is required at generation time. GEOS floating computations use an explicit 1e-8 area/length tolerance for comparisons and are cross-checked against exact rational shoelace areas of the Decimal-coordinate model.

## Architectural Concept Design

Source: https://github.com/Mhrnqaruni/ai-agent-skill-architectural-concept-design at **93c3d79e296c1674136edfdf85ca67751c08e797** (2026-11-08). Main code is **MIT**; vendored three.js has its own MIT notice. **PyMuPDF is AGPL/commercially licensed**, so its PDF/PNG drawing path is evaluated only in the separate environment; it is not a dependency of our product. No external AI agent/eval/API is run.

Maturity: schema-backed JSON, CLI checks, geometric/rule modules, DXF/PDF drawing set and area schedules; concept-stage rectangle limits and configurable defaults, not a jurisdictional code auditor. It does not search layouts automatically from Briefs: an agent/user must provide `design.json`. Future shared-model adaptation is viable through a rectangle/opening mapping, but native names/revisions do not replace the required stable element IDs and ChangeSet model.

Real commands: native `concept.py check ... --json` and `build ... --skip-model --out ...` on the repository's licensed public template; they returned zero errors/warnings and produced five DXF drawing sheets plus a true-size metre DXF (about 84 KB), PDF and PNG. The DXF was independently re-read with zero audit errors/repairs. We also executed **36 selected upstream geometry/model/rule tests**, including negative controls for access, areas and openings. No WebGL/Chrome render is needed for this path.

Native sample built area is **50.4 m²**; it is a capability fixture, **not** the MVP's 10×8 six-space acceptance case. Local native drawing build was about 5.6–6.9s with roughly 121–187 MiB process peak across attempts. Editing JSON and regenerating drawings works; solving a new layout still requires another planner. Reusing the entire drawing set would add PDF/render/template assumptions and licensing dependencies beyond the required SVG/DXF scope, so the product uses the already installed ezdxf API directly.

## Reproduction and evidence interpretation

`tools/plan_eval/evaluate.py` verifies clean pinned checkouts, runs each route in measured child processes, records commands/return codes/wall/CPU/RSS/stdout/stderr and produces a summary. The separate locked environment installs no GUI or ArchiCAD bridge. Selected tests and source pins are explicit; no claim is made to have run every upstream test or certified either project's advertised building rules.

Results/resource figures are observations for different native capability cases, budgets and process imports. Only the **product's own model → independent checks → DXF readback** qualifies minimum MVP acceptance. A rich upstream feature list, native FEASIBLE flag, successful build, PDF render or passing software test never substitutes for that gate. In the final artifact, `engine-comparison/` is deliberately separate from accepted `product/` files.
