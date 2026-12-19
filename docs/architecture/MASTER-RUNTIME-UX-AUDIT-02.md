# Master-guided runtime and usability audit — 2026-11-30

## Scope and evidence
Baseline 8f92a186f90ddb5e2b351760124b5d68ec41abea, nine workflows successful. Actual Chromium acceptance run 46328205534, artifact 15336179163: 18 actual downloads, source recovery, site overlay, mobile width and negative cases PASS; interactive edit/undo DEFERRED; professional quality and daylight/furniture unverified. Screenshots reviewed (not a human participant study): 09-bound-site-overlay 1440×4945, 10-mobile 390×10073, 11-program-allocation 1440×3378. The master remains the normative engineering guide, not a requirement to create one function per registry entry. Research branch and Studio still diverge (47 research-exclusive vs 36 Studio-exclusive commits at 45f7a2d); H/local reconciliation remains unavailable. No official benchmark run.

## Scientific basis
- https://www.sciencedirect.com/science/article/pii/S0926580520301199 — graph grammar converts high-level relations to layout topology. Supports master FCM-09, not a universal solver claim.
- https://doi.org/10.1111/CGF.14451 — graph-theoretic and optimization methods for distinct dimensioned plans. Supports separating topology from geometry, subject to applicability.
- https://doi.org/10.1016/j.foar.2023.04.003 — graph-based 3D spatial organization; use as research direction, not evidence that current engine has multi-storey geometry.
- https://www.nngroup.com/articles/usability-heuristics-complex-applications/ and https://www.nngroup.com/articles/progressive-disclosure/ — contextual feedback, recognition and progressive disclosure.
- https://www.w3.org/TR/WCAG22/ — reflow, focus visibility and operable targets; no WCAG conformance claim from width-only check.

## Findings, remedy, and gate
| ID | severity | evidence and gap | action and acceptance |
|---|---|---|---|
| A01 | critical | SpatialProgram lacked functional relations; PlanBrief remains six roles and one floor | 0c135a2 implements directional same-level group presence and separate-level constraints, independent failure with relation/level IDs; extend immutable hierarchy and G_req/G_adj/G_acc distinctly; no claim of geometric adjacency |
| A02 | critical | program allocation is capacity-only; no geometry link | G2/G4: qualified domain, child floor/unit program, graph grammar, bounded NoOverlap2D or connected-cell realization, vertical core agreement and physical independent checks; demonstrate one multi-storey concept and adversarial variants, not a fixture |
| A03 | high | two objectives may produce equivalent allocations; current geometric graph search remains bands | semantic repeat detection and measured Pareto archive in same P; graph rewrites with evidence, compare equal budgets; preserve baseline |
| A04 | high | program solver failure lacked quantified explanation | 82c2a6f independent necessary area/slot bounds; no fabricated root cause; next CP-SAT assumption core and R2/R3 under original P |
| A05 | critical | no unified job broker for area allocation; synchronous server lock and bounded solve, no subprocess confinement/durable history | route through existing typed task and isolated worker, resource accounting, cancellation, persisted evidence; stress and duplicate admission tests |
| A06 | high | no local program-chat integration; old assistant can propose edits for wrong active mode | 379b174 disables incompatible assistant controls and pending proposals in program mode; next shared typed natural-language proposal to confirmed SpatialProgram; do not silently fall back to dwelling |
| A07 | high | user sees source diagnostic block after confirmation, drawing below fold | 45f7a2d compact source acknowledgement and collapsed details, active workspace navigation, mobile design-first; keep all evidence accessible |
| A08 | high | same gross cap/reserve imposed by UI despite per-floor API | 379b174 per-floor overrides and validation; browser exercises payload difference |
| A09 | high | no graphical editing, persistence, general project export | canonical transactions, exact plan/preview/CAD identities, version history and undo with conflict tests; local desktop acceptance |
| A10 | high | no verified professional design quality, daylight, furniture, ML or semantic CAD interpretation | master PM with measured applicable metrics, sourced knowledge and licensed data; qualify independent held-out evaluation, no fabricated claims |
| A11 | medium | screenshots still long, technical status and cards dominate, keyboard/focus/RTL not fully evaluated | task-centered canvas, contextual action bar, collapsible inspector, keyboard/screen-reader evaluation, compare task completion and errors with real architects |
| A12 | high | research and runtime divergence, source registry incomplete | complete G0 trace across 150 families, classify actual source and test; reconcile H/Git without overwriting local work |

## Verified intermediate UX evidence
45f7a2d Linux acceptance 46328802826 PASS, artifact 15336812835, no JS errors and 18 actual downloads. Screenshots: 1440×4650 bound site, 390×9713 mobile, 1440×2476 program. Source details collapse; more plan visible. Program screenshot content changed (added relationships), so page height is descriptive, not controlled usability timing. Full user task speed, accessibility, final Windows acceptance and user-file/local Ollama not yet established.

## Completion
Partial implementation, no gate closure from this audit. Prioritize A02/A05/A06 next only with actual executable and independent evidence; continue A03/A04 and UX with every vertical slice. Main and frozen master unchanged, no paid API or Codex use.
