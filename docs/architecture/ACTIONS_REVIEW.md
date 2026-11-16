# ARCH-TREE-01 — GitHub Actions architecture review

Snapshot: main `3416e184`, #25 `e2c3ba43`, #27 `2954647a`, #28 `ab6b48c9`, #29 `95c86297`. This is a review of checked-in workflow definitions and visible successful runs, not a measurement of billing or runner-wide resource usage. No workflow is changed in this mission.

## Existing CI and bounded jobs

| Location / workflow | Trigger and runner | Timeout / retention / role |
|---|---|---|
| IN_MAIN [foundation-ci.yml](../../.github/workflows/foundation-ci.yml) | push + pull_request + manual; ubuntu-24.04 | 5 minutes; no upload step. Locked Python3.12, schema, Ruff, pytest. Both push/PR can duplicate a commit run |
| IN_MAIN [cloud-smoke.yml](../../.github/workflows/cloud-smoke.yml) | path-filtered PR + manual; ubuntu-24.04 | 5 minutes; 1-day JSON/manifest artifact; synthetic infrastructure check |
| IN_MAIN [dxf-input.yml](../../.github/workflows/dxf-input.yml), [dxf-file-job.yml](../../.github/workflows/dxf-file-job.yml) | path-filtered PR; ubuntu-24.04 | 5 minutes each; 1-day input/analysis/report artifact, bounded DXF fixtures |
| IN_MAIN [dxf-inspection.yml](../../.github/workflows/dxf-inspection.yml), [dxf-evidence.yml](../../.github/workflows/dxf-evidence.yml), [dxf-dimensions.yml](../../.github/workflows/dxf-dimensions.yml) | path-filtered PR; ubuntu-24.04 | 5 minutes each; 1-day geometry/evidence JSON and manifests |
| IN_MAIN [dxf-crosscheck.yml](../../.github/workflows/dxf-crosscheck.yml), [dxf-column-crosscheck.yml](../../.github/workflows/dxf-column-crosscheck.yml) | path-filtered PR; ubuntu-24.04 | 5 minutes each; 1-day candidate-check JSON and evidence |
| IN_MAIN [dxf-browser-acceptance.yml](../../.github/workflows/dxf-browser-acceptance.yml) | path-filtered PR; ubuntu-24.04 | 5 minutes; 1-day screenshots; transient loopback app, installed Chrome, pinned playwright-core; not a public server |
| IN_PR #25 Windows portable | relevant-path PR + manual; windows-2022 | 18 minutes; 7-day portable package/browser evidence; not proof of a Revit/ETABS/SAFE connector |
| IN_PR #27 HYWE headless | relevant-path PR, named-branch push, manual; ubuntu-24.04 | 8 minutes; bridge command 360s, child timeout/CPU120s, .NET logical CPUs2/managed heap1GiB per process; 7-day JSON/log/resource artifact |
| IN_PR #28 HYWE geometry | relevant-path PR, manual; ubuntu-24.04 | 8 minutes; evaluation360s, tests90s, child/CPU120s and .NET2/1GiB bounds; 7-day JSON/SVG/log/JUnit artifact |
| IN_PR #29 Architectural plan MVP | **all PRs** + manual; ubuntu-24.04 | 8 minutes; 120s tests,60s product,180s comparison/90s native command, CPU120s and virtual-address4GiB per constrained process, solver1 worker/5s per family, OMP/BLAS1; 7-day JSON/SVG/DXF/HTML/history/comparison/JUnit/log artifact |
| IN_PR #12 Mission Gate | pull_request_target, trusted base checkout only | Policy proposal absent from main; stale mission locks and required-check configuration need separate human review; not an active enforcement claim |

The ten main workflows set read-only contents permissions and check out with persist-credentials false. Main has time bounds but **no explicit workflow CPU/RAM cap**, no global concurrency cancellation and no measured peak memory for the whole suite. Runner provisioning is not a promised CPU/RAM contract. .NET heap and Python virtual-address ceilings above are per-process limits, not aggregate job memory guarantees.

## Resource and download evidence

- [Main Foundation success](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044): 538-test baseline, not 568.
- [HYWE bridge implementation run](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108): committed report observes ~25.513s bridge wall,146040KiB max child RSS; setup/build-server accounting excluded.
- [HYWE geometry implementation run](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296): ~17.559s evaluation wall,145652KiB max child RSS; native repair REJECTED despite green workflow.
- [MVP implementation run](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43863930500): 568 tests19.84s; product0.498s/152256KiB peak process RSS, not total job consumption. [Artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43863930500/artifacts/14223903920), extract `product/index.html`. [Final #29 run](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43864329630) also succeeds. Native comparison outputs are explicitly outside accepted product files.
- Retention is finite (main1day; research/MVP7days). Run logs/source pins and committed small evidence summaries remain the index; if an artifact expires, run the pinned public fixtures again. Do not promise a historical download is permanent.

## Changes considered and deferred

1. **Reusable workflows:** repeated checkout/uv/schema/test setup could become a `workflow_call` CI job later. A reusable job is not an in-job setup macro; moving each specialized job would alter permissions, path triggers and artifact context. No demonstrated correctness issue warrants refactoring ten working workflows during a documentation mission.
2. **Heavy vs general CI:** main's specialized jobs already use paths. HYWE workflows have isolated pins/locks and concurrency; #29 isolates AGPL evaluation from product dependencies but currently runs native external probes on every PR. Before adoption, review moving that comparison to relevant paths/manual scheduled benchmark while retaining required product acceptance and downloadable evidence. This is proposed work, not a silent edit to #29.
3. **Duplicate push/PR runs and concurrency:** a future CI-only change may keep one required PR run and cancel superseded runs without cancelling needed manual evidence. Decide required status semantics first; do not remove existing tests now.
4. **Security and control:** no paid API/custom token needed for fixtures; Actions' normal checkout/artifact permissions are infrastructure. Never execute untrusted PR code under a privileged pull_request_target gate. No repository settings or branch protections were inspected/changed with administrative access; required enforcement is unverified.
5. **No always-on services:** job-scoped local HTTP/browser tests are finite acceptance tools. Interactive chat/storage belongs in 02's future application service. Installed Windows software control requires the separately authorized local bridge and a real application round trip, never an indefinite hosted runner.

Decision: document the functioning architecture and limitations. Keep workflows byte-for-byte unchanged; no second repository, paid infrastructure or new dependency. See [ADR002](../decisions/002-actions-batch-execution.md).
