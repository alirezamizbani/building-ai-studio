# ADR 001 — Preserve the modular monolith and canonical model

Version 1; 2026-11-16; proposed for human review in ARCH-TREE-01, records the existing boundary decision. Scope: ten existing module owners.

Decision: one Building AI Studio repository/product, ten modules with existing paths, public contracts 1.0.0 and a single authoritative building model in 05. A rendered SVG never becomes the source of model truth. No mass moves or extra top-level architecture packages.

Why / alternatives: main already has a working install/import/contract baseline; microservices, a second repository and a new parallel model would add migration/identity costs without demonstrated need. PR #29 demonstrates construction, export, validation and real version changes through one model.

Consequences: specialized engines are replaceable adapters; stable IDs and version provenance cross exports; extensions preserve imports or require an explicit compatibility decision. Full model is IN_PR, not IN_MAIN. General building/BIM schema remains future work.

Evidence: [boundaries](../architecture-boundaries.md), [main 3416e184](https://github.com/alirezamizbani/building-ai-studio/commit/3416e184ae78a61c2fd5cc4a89161998b9dd6943), [#29 model/history source](https://github.com/alirezamizbani/building-ai-studio/tree/95c86297fb6a7334e24e885b95f4bbea62800ab0/src/building_ai/building_model), [official roadmap](../MASTER_ROADMAP.md).

Other decisions: [002 batch](002-actions-batch-execution.md), [003 planner](003-bounded-plan-engine.md), [004 HYWE](004-hywe-research-boundary.md), [005 Coordinator](005-shared-coordinator.md). Modify with a version/reason/evidence; supersede explicitly rather than silently rewriting rationale.
