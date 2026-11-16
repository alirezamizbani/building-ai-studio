# ADR 003 — OR-Tools + Shapely for the bounded plan MVP

Version 1; 2026-11-16; proposed architectural ratification of #29's tested branch decision; adoption into main awaits its review/merge.

Decision: use optional locked OR-Tools 9.14.6206 CP-SAT (Apache-2.0), Shapely 2.1.2 (BSD, GEOS LGPL terms) and existing ezdxf (MIT). Keep a small explicit Brief/model adapter, three finite topology families and independent geometry/access/DXF gates. INFEASIBLE/UNKNOWN remain distinct; no synthetic rescue geometry.

Alternatives actually executed: FloorPlan6 at 0f8a142 (AGPL-3.0), native apartment FEASIBLE but bounded house UNKNOWN in CI; some local house runs succeeded. Architectural Concept Design at 93c3d79 (MIT main code, PyMuPDF AGPL/commercial PDF path) successfully checked supplied JSON and built CAD but does not solve a new Brief. HYWE is addressed in ADR 004. No upstream AGPL code was copied into the product; isolation is not legal clearance for later adoption.

Consequences: reproducible 10×8 m one-floor concept scope, not a general architectural designer or regulation certification. Common model is independent of solver; output areas are measured from geometry. Review licenses again before distribution or integrating other engines. No new dependency is installed by ARCH-TREE-01.

Evidence: [#29](https://github.com/alirezamizbani/building-ai-studio/pull/29), [executed comparison](https://github.com/alirezamizbani/building-ai-studio/blob/95c86297fb6a7334e24e885b95f4bbea62800ab0/docs/plan-mvp/engines.md), [CI evidence and five-pair readback](https://github.com/alirezamizbani/building-ai-studio/blob/95c86297fb6a7334e24e885b95f4bbea62800ab0/docs/plan-mvp/evidence/ci-verification.json), [final branch CI](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43864329630). Minimum MVP_PASS, three options PASS and Undo PASS are separate branch-level results.
