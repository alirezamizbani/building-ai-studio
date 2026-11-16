# PRODUCT-INTEGRATION-01 — local deterministic plan Studio

## Mission A: accepted limited engine in main

Only [PR #29](https://github.com/alirezamizbani/building-ai-studio/pull/29) was squash-merged after verifying its **current** head e47cca41, clean mergeability and downloaded current-head artifact. New main: [`fa6217afca11955cb11fc1c06957a7d14d30e877`](https://github.com/alirezamizbani/building-ai-studio/commit/fa6217afca11955cb11fc1c06957a7d14d30e877), exact tree of reviewed head.

- [Foundation main run43898846125](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43898846125): Ruff/Schema successful; **538 passed +38 explicitly optional skips in22.53s**. This is not complete planner acceptance.
- [Dedicated workflow manually dispatched on that main commit43898898041](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43898898041): **576 passed in24.19s, zero skips**, Ruff and2 Schema catalogs/17 models; three models, readback, distinct options, actual edit/Diff/Undo, repeat, native INFEASIBLE/UNKNOWN, spatial report and external probes successful.
- [Main artifact14241545461](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43898898041/artifacts/14241545461) was downloaded and independently rechecked with `tools/plan_acceptance.py`: ACCEPTANCE_PASS. SHA256 `dbfb1a531ce14a051cba71bbad53e3934480d59adc40a28c511df5ea2fcf772b` matched GitHub. No branch-old CI substituted for main acceptance.

Only after this success was branch `integration/product-integration-01` created from that main. Acceptance is **bounded concept generation only**: [PRODUCT-REVIEW-01](product-review/README.md) remains NEEDS_DESIGN_REVIEW; north, windows, daylight, furniture, equipment and code remain UNVERIFIED. Engine merge is not architectural approval.

## Smallest integration and running it

```bash
uv sync --locked --extra plan
uv run --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765
# Open exactly http://127.0.0.1:8765/plan/
# Ctrl+C stops the foreground process and cleans this session's temporary jobs.
```

The previous command without `--plan-studio` keeps the original DXF window/API. With the opt-in flag, the existing gateway exposes an additional page and a navigation link; the old DXF routes/assets remain. No separate repository, framework, public API-contract revision, paid API, permanent hosting or new runtime dependency is introduced. Tested on Linux/POSIX and Chrome/Chromium; native Windows resource confinement/portable packaging is **DEFERRED**.

[PR #25](https://github.com/alirezamizbani/building-ai-studio/pull/25), head e2c3ba43, was reviewed read-only. It adds comparison/chat/CAD bundling/Windows packaging with unresolved user acceptance and conflicts. Reusing main's existing loopback HTTP/HTML infrastructure is smaller and avoids importing its unaccepted assistant/MLightCAD/provider/package stack. #25 and all other PRs remain unchanged.

Flow: **User Brief → current02 Gateway → bounded child → existing08 solver → existing05 model → existing10 verification → backend SVG →03 views + actual downloads**. No geometry is reconstructed by frontend. Area/dimensions come from the canonical model and are rechecked against downloaded files. Generic Coordinator/chat/Dock and software connectors remain future work; this deterministic Job service is not another AI brain.

## Functional boundaries

| Capability | Acceptance scope |
|---|---|
| Width/length/entry and six-space area/side/aspect input | Real backend Brief, editable values, explicit fixed assumptions; one storey and0.1m grid,4–20m site dimensions |
| Generate + Job state/errors | Real asynchronous child execution; QUEUED/RUNNING/COMPLETED/NO_SOLUTION/FAILED; invalid input rejected before job creation |
| Three plan images and room dimensions/areas | Backend-generated SVG and canonical model; 10×8 public Brief actually executed, not fixed result cards |
| Model JSON/SVG/metre DXF/geometry-CAD-area-access reports | Actual allowlisted downloads for each accepted option |
| Version and Diff view | Real backend-generated sample edit setting Bedroom A minimum/target14m²; parent/version IDs and actual changed geometry displayed/downloaded |
| Interactive version editing / Undo | **DEFERRED**. Button disabled; no pretend undo endpoint. Rerunning a Brief creates another Job, not a user-controlled revision of the previous Job |
| Automatic engine edit/Undo evidence | Existing backend behavior retained and tested; its report does not make interactive Undo PASS |
| UNKNOWN / INFEASIBLE | Native outcomes, no plan cards or accepted CAD exposed; previous views cleared before each submission |
| Architectural quality / daylight / furniture / codes | NEEDS_DESIGN_REVIEW / UNVERIFIED, not approved |
| Cancel/resume, durable storage/auth/multi-user/Windows apps | DEFERRED; per-process temporary local session only |

Non-default Briefs can produce fewer options, no solution or a genuine execution error; the existing sample version operation is not a generalized design-edit feature. Any backend exception/resource termination is terminal FAILED with no accepted images, never fabricated fallback geometry. This mission does not expand or rewrite the solver.

## Execution/security limits

- Only `127.0.0.1` and exact Host; POST requires exact local Origin and same instance CSRF token. Read-only CORS policy, same-origin resource policy, no-store/nosniff and strict CSP; no unsafe-eval or CDN assets.
- JSON max **65,536 bytes**, ten-second HTTP socket timeout, existing Pydantic PlanBrief validation; bounded site/grid/area/aspect/solver budget. No arbitrary commands, output paths or filenames accepted.
- One active child; second job409, maximum8 retained Jobs/session then429. UUID route tokens map only to generated files; encoded/traversal/unaccepted files404. No request-supplied filesystem path is used.
- Child: **45s OS CPU,4GiB address space,2MiB per-file hard limits**, one solver worker, OMP/BLAS1; parent kills/reaps process group after **60s wall**.16MiB post-run aggregate-output acceptance ceiling; this aggregate check is not a hard filesystem quota during execution. All retained files are removed on normal shutdown; abrupt OS/process loss is not durable storage.
- Existing public `JobRecord`1.0.0 is reused for operational metadata with canonical UUID/project, UTC, one task ceiling and **zero model calls**. Gateway QUEUED maps to PENDING; NO_SOLUTION maps to operational COMPLETED with separate solver outcome. Public enums/schemas are unchanged.
- Child receives a minimal environment, no inherited GitHub/API/model keys or GITHUB_ACTIONS success flag. A locally served solve reports LOCAL_GEOMETRY_PASS even when a browser test runs in Actions; workflow evidence, not an environment flag, establishes E2E acceptance.
- POSIX confinement only is claimed. No Revit/AutoCAD/ETABS/SAFE operation, GPU, Codespace, model API or permanent service.

## Real tests and evidence protocol

`tests/test_plan_studio.py` covers actual HTTP/solver/download/readback; native UNKNOWN/INFEASIBLE; bad input and Host/Origin/CSRF/type/size; protected paths and disabled routes; concurrency/quota; actual child timeout/kill/reap; and OS enforcement of memory/file/CPU limits. CPU test lowers its child fixture to1s for bounded verification; production remains45s. No resource limit is applied to the test parent.

`scripts/plan-studio-acceptance.cjs` uses pinned playwright-core1.51.1 and actual Chrome. It submits10×8 from the UI, observes true state, loads3 real SVGs, clicks23 actual downloads, inspects displayed areas/dimensions and real version/Diff, verifies disabled interactive Undo, and exercises invalid/UNKNOWN/INFEASIBLE inputs with empty result cards. Browser downloads are spaced below Chromium flood protection; CSP remains strict. `tools/check_studio_evidence.py` independently re-reads downloaded models/DXF, visible values, actual ChangeSet/parent/Diff and negative outcomes, then writes a standalone screenshot/evidence index.

[Workflow](../.github/workflows/plan-studio.yml): standard ubuntu24.04,6-minute job,120s API-test and180s browser-command bounds, seven-day artifact `PRODUCT-INTEGRATION-01-<run_id>`. Existing full planner workflow remains separate and executes all existing/new Python tests with plan extra and rejects skips. Standalone artifact includes PNG screenshots, actual model/SVG/DXF/report downloads, submitted Brief, Job transitions/limits, API JUnit/logs and readback results; open `index.html` after extraction.

Local preliminary evidence:20 API/resource tests passed17.78s; a complete596-test run passed41.22s before adding a separate real11×8 dimension-change test (now21 API cases /597 total); actual Chromium156 browser flow and23 downloads passed, independent readback STUDIO_E2E_PASS. Final full-suite/Actions/PR links follow after execution. These figures do not count selected tests twice in the complete test total.

## Verified integration acceptance — PR #31

[Review PR #31](https://github.com/alirezamizbani/building-ai-studio/pull/31) targets main fa6217a and remains unmerged. [Full planner/regression run43906351673](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43906351673), commit `3868d82274680f89488babf689b6a64eb9694ef6`: **597 passed in33.59s, zero skips**, Ruff/Schema successful. This is576 accepted tests plus21 API/resource tests, not an aggregate with duplicated selected suites. [Original DXF browser acceptance43906351638](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43906351638) and Foundation also passed.

[Actual local-Studio/Chrome workflow43906351826](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43906351826): **21 API/resource tests passed15.63s / zero skips**, actual Chrome157.0.8103.50,10×8 form→gateway→solver→model→verification→three loaded SVGs,23 user-clicked downloads, visible numeric readback, real backend sample version/Diff, invalid Brief400 and native UNKNOWN/INFEASIBLE empty-view states. A separate actual11×8 API case confirms dimensions reach new geometry, rather than returning a fixed sample. No JavaScript exceptions occurred. Interactive editing and Undo remain **DEFERRED**, with Undo disabled.

[Download screenshots and actual files](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43906351826/artifacts/14245107378),978713bytes; retain until2026-11-23. Extract and open **index.html**. Six PNGs cover form,three plans,version/Diff,invalid input,UNKNOWN and INFEASIBLE. Downloaded models/SVG/DXF/control reports,Job/JobRecord/limits,submitted Brief,JUnit and logs accompany them. This is a real browser capture, not a mockup.

The archive was downloaded and SHA256 **b80f1ba21d61570fd4442305795f3d7ad3329e10bf760fb6d1d67705cb29bf28** matched GitHub. Every Manifest hash was independently rechecked; downloaded canonical models and four DXFs (three options plus edited version) were re-read against geometry/area/visible dimensions, actual parent/ChangeSet/Diff and negative Job outcomes: **STUDIO_E2E_PASS**. [Committed recheck evidence](studio-evidence/ci-verification.json). An early evidence-packaging defect hashed a log before it finished; fixed by stopping producers before snapshotting and checking all hashes before upload. Only the corrected/downloaded artifact above is final evidence.

Core solver/model/history/export/verification/public-schema/dependency files remain byte-identical to accepted main. Only the adapter,UI,test/evidence plumbing and state documentation changed. Quality remains NEEDS_DESIGN_REVIEW and environmental/furniture/code claims UNVERIFIED. No other PR was changed or merged. The next step is human review of #31, not automatic deployment, engine expansion or merging #25.
