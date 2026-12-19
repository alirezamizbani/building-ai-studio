# General architectural design research — executable extension plan

Date: 2026-11-30. This is a scoped continuation of the frozen master, not a replacement architecture. Baseline 3cbeacaded53ccdf7e6a7fd2a1f417b8b2155dd8: all nine Actions workflows passed; qualification covers the existing small rectangular dwelling profile, not general buildings.

## Evidence and method selection

- Graph grammar: *Generating layout designs from high-level specifications*, Automation in Construction (2020), https://www.sciencedirect.com/science/article/pii/S0926580520301199 — represent relations before geometry, use bounded graph rewrites. Do not hard-code a solver per building use.
- *Transforming an Adjacency Graph into Dimensioned Floorplan Layouts*, https://doi.org/10.1111/CGF.14451 — graph-theoretic topology plus linear optimization; investigate compatible graph representations. Not evidence of general nonrectangular/multifloor feasibility.
- *An approach to the multi-level space allocation problem in architecture using a hybrid evolutionary technique*, https://www.sciencedirect.com/science/article/pii/S0926580513001027 — allocate space across levels and account for vertical circulation interactions. Reserve cores before local solve, verify vertical connectivity.
- *An Automated Pipeline for Modular Space Planning Using Generative Design Within a BIM Environment*, https://doi.org/10.3390/app152011189 — modular multi-storey allocation, adjacency, cohesion and core placement objectives. Modular grid is a qualified representation, not universal.
- Graph2Plan, https://arxiv.org/abs/2004.13204, and House-GAN++, https://arxiv.org/abs/2103.02574 — graph-conditioned residential proposals and iterative refinement. Dataset domain limits matter; treat model outputs as proposals, never verified geometry.
- *Multiobjective Design Optimization of Building Space Layout, Energy, and Daylighting Performance*, https://doi.org/10.1061/%28ASCE%29CP.1943-5487.0000669 — Pareto-based exploration. Use comparable measured metrics; explicit uncertainty and missing-input status.
- *Automated floorplan generation in architectural design: A review of methods and applications*, https://www.sciencedirect.com/science/article/pii/S0926580522002588 — distinct application domains and benefits; no universal performance claim.

## Executable slice

The same Studio/site registry and CP-SAT backend now admit a confirmed use-agnostic SpatialProgram: per-floor capacity/reserve, arbitrary counted groups, exact area, optional eligible levels, total area limit, site source binding. Two bounded allocation objectives (balanced load, concentrated groups), independently recomputed count/capacity matrix. Outputs are area studies only, not geometric candidates, CAD, accessibility, structural or regulatory approval. No default gross coverage or floor area inferred. UI supports uniform per-floor capacities for now; API supports distinct capacities. Max 30 levels, 40 groups, 1000 instances, two seconds per strategy with one CP-SAT worker. This operation uses server admission lock; full worker isolation/resource ledger remains open. Site rectangle admission extended to 4–200 m; old geometric solver stays 4–20 m. No silent fallback from a large project to the old dwelling solver.

GRAPH_SEARCH selects distinct verified alternatives with measured Pareto membership before area-error tie-break. This is selection among solved candidates, not yet full metric feedback or a multiobjective CP-SAT compiler.

## Next executable dependencies (master G2–G9 remain open)

| slice | code and gate |
|---|---|
| G2 / H0–H2 | Expand SpatialProgram to immutable hierarchical site/block/floor/unit/space graph and typed desired adjacency/access/visibility; explicit allowed polygons, exclusions, unknowns and authority. Compile and check aggregate conservation, capacity and relation coverage. Separate gross/net/reserves. |
| H1 | Graph grammar operators split/merge/attach/ring/cluster/spine; enumerate valid graph rewrites, enforce relation and core constraints. Compare equal-budget against band baseline; measure valid distinct graph signatures. |
| H2–H5 | Reuse CP-SAT/geometry backend through one strategy compiler; independently verify real placement, walls, circulation/portals, shafts and vertical core alignment. Initially one supported rectilinear multi-level profile; report unsupported geometry honestly. |
| IEM/ROM | Coordinator owns state and resource ledger; conflict feedback to originating scale, bounded R1/R2/R3, same original P, independently verified V1-to-V2 and blind-retry comparison. |
| PM | Bind per-metric methods, units and scenarios; search nondominated archive, no universal aesthetic score. Add weighted physical walking distances, privacy, furniture only with required information; daylight proxy vs simulation clearly separated. |
| Knowledge/ML | Licensed precedents, normalized graphs with provenance, retrieval then optional local graph model, held-out domain evaluation and ablation; never extrapolate residential RPLAN to school approval. Local/free-first. |
| Studio | Project-scale program, site, concept, floor/unit drilldown, comparison and edit/diff/undo in one workspace. Keep technical evidence secondary and show active scope, stale result and unsupported features. Durable projects, program chat, exact geometry and CAD linkage remain gates. |
| Lab | Predeclared DEV cases: 26 units/5 floors, school with user-specified groups, mixed-use with forbidden floors, infeasible capacity, scale fault and vertical conflict. Then matched A/B/C and protected official benchmark under existing policy. No new official run here. |

Acceptance requires actual output on the exact candidate, independent positive/negative evidence, Windows and Linux browser acceptance, real local site/CAD checks. No claim that arbitrary buildings or 26-unit floor plans are ready. No paid API or Codex runtime dependency.
