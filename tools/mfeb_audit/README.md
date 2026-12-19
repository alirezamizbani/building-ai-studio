# MFEB baseline audit (MFEB-AUDIT-01, owner 10 / LAB)

**UNOFFICIAL only.** This is an external assessment overlay, never a competing generator or product verifier. It uses the existing locked `plan` extra. No H25 replacement, run-slot consumption, code-pack approval, paid model call or architecture change.

## Run at exact pins

Workflow `MFEB independent audit smoke` compares the same existing dev inputs against **main**, **PR61** and **PR64** in isolated locked environments. Those labels identify revisions, not the research A/B/C/D configurations. It checks the SHA and tracked working-tree cleanliness, runs hand-built evaluator tests before product execution, captures logs/resources/profile calls, independently scores all raw model candidates, and keeps missing/timeout/unknown results separate. The positive witness, certified area-impossible input and forced-low-budget control are separate outcomes, not an architectural yield estimate. Artifact hashes cover the raw files. The deterministic CP-SAT route uses seed 0 and native family timeouts, not equal compute budgets. Instrumented elapsed time is not a speed benchmark.

For the PR64 pin the workflow also performs a real loopback DXF upload → generation API → canonical model/SVG/DXF download with the genuine confined worker (profiling wrapper only), measures geometric agreement with exported site/room/opening polygons, and runs an injected R1 V1→V2 trial plus a native unsupported-defect negative. **Injected repair is not natural repair rate.** No rendered browser-quality judgment, actual DWG converter, native AutoCAD/Revit, Qwen language benchmark or multifloor product claim is implied. Capability matrix distinguishes source claims from observed function calls, not causal contribution or full G/P gate qualification.

From the audit checkout (a separate clean product checkout at a pin):

```sh
uv sync --locked --extra plan
uv run --extra plan python -m unittest discover -s tools/mfeb_audit -p 'smoke_*.py' -v
# Use the product's locked Python to execute the external adapter:
/path/to/product/.venv/bin/python tools/mfeb_audit/run_baseline.py --source /path/to/product --label PR64 --output audit-evidence
/path/to/product/.venv/bin/python tools/mfeb_audit/api_probe.py --source /path/to/product --output audit-evidence/api
/path/to/product/.venv/bin/python tools/mfeb_audit/repair_probe.py --source /path/to/product --baseline audit-evidence --output audit-evidence/repair
/path/to/product/.venv/bin/python tools/mfeb_audit/capability_matrix.py --source /path/to/product --output audit-evidence
```

Run API probe from the product working directory on CI. `STAGED_LOCAL` is intentionally unpinned and not official. The standalone audit tests are not collected by Foundation pytest, because the plan extra is optional there. They are executed explicitly before any audit cases.

## Scope and remaining blockers

Independent evaluator reads raw serialized models and the **original external brief**. Checks SI polygons, floor/site containment, room/wall overlap, unlabelled voids, exact roles, minimum/maximum clear area, rectangular dimensions, actual two-sided portal contact, width, graph reachability and exterior entrance position. Separate absolute area and length tolerances are experimental, not code. It does not import `verify_plan`, `verify_dxf` or any product geometry routines. Limited to current rectangular floor/rooms; no full continuous passage-probe or egress-fire, daylight/window, privacy, structure, furniture, vertical consistency, regulatory or preference assessment. It does not verify physical wall thickness or arbitrary nonrectangular layouts. Unknown mandatory evidence does not pass. Omitted windows are explicitly outside these *existing* MVP fixture requirements only, not a default for new briefs. Selector and evaluator remain separate.

The original H25 corpus and daily-run ledger were not found in the recursively inspected exact Git trees of main, PR61 or PR64. They may exist locally/on H. `H25-RESULTS.json` is BLOCKED and score null; no official test started. Acquire original corpus/hash/ledger and verify policy/current Studio revision before any official run. Preserve existing benchmark and frozen MFEB. PlanGrader license/format and architecture quality metrics, real DWG, A/B/C/D causal ablations, 150-family runtime inventory and local Qwen remain unqualified. Do not rank engines from the three control cases. Prior CI: [Foundation collection failure](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50481640670), [prior plan MVP pass](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50481640663), [prior audit smoke pass](https://github.com/alirezamizbani/building-ai-studio/actions/runs/50481640667); these predate the current revision.
