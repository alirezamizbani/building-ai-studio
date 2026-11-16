# ARCH-TREE-01 — AS_IS evidence and review report

Snapshot 2026-11-16 UTC; read-only GitHub branch/PR/run queries and fetched Git objects, before edits. Main `3416e184ae78a61c2fd5cc4a89161998b9dd6943`. Branches below are observations, not endorsements or current authorization. [Official ledger](../MASTER_ROADMAP.md) · [state index](../PROJECT_STATE.md) · [AS_IS / TO_BE](../SYSTEM_ARCHITECTURE.md).

## Exact PR and CI inventory

All six requested PRs are OPEN and unmerged. #26 is draft. #12 GitHub reports mergeable=false; the others report true at snapshot. This describes merge computation, not acceptance or lack of semantic conflicts.

| PR | Head commit | Base | Latest relevant successful workflows |
|---|---|---|---|
| [#12](https://github.com/alirezamizbani/building-ai-studio/pull/12) | `c35025345d275987e8e0a49f2cce1b0f947d9f0e` | `main` | [Foundation CI 43309290419](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43309290419) |
| [#25](https://github.com/alirezamizbani/building-ai-studio/pull/25) | `e2c3ba432c370d2731d70b4fe5c3e8e3c957701c` | `main` | [Foundation CI 43419377667](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377667); [DXF Browser Acceptance 43419377533](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377533); [Windows Portable Studio 43419377618](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43419377618) |
| [#26](https://github.com/alirezamizbani/building-ai-studio/pull/26) | `e371d2a11753bbfb89303bc75648783c8c098273` | `main` | [Foundation CI 43442263743](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43442263743) |
| [#27](https://github.com/alirezamizbani/building-ai-studio/pull/27) | `2954647acdb14a7468ef1c1a9c34f834c7b9d37b` | `main` | [Foundation CI 43838337445](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43838337445); [HYWE headless spike 43838337916](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43838337916) |
| [#28](https://github.com/alirezamizbani/building-ai-studio/pull/28) | `ab6b48c90fdf946938bfed70ed3a6ff9bc404ff4` | `spike/hywe-headless-bridge` | [Foundation CI 43843969898](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843969898); [HYWE geometry spike 43843969904](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843969904) |
| [#29](https://github.com/alirezamizbani/building-ai-studio/pull/29) | `95c86297fb6a7334e24e885b95f4bbea62800ab0` | `main` | [DXF Geometry Inspection 43864329642](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43864329642); [Foundation CI 43864329562](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43864329562); [Architectural plan MVP 43864329630](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43864329630) |

## Remote branches at snapshot

`GET /repos/alirezamizbani/building-ai-studio/branches?per_page=100` returned 30 branches (single page). Old milestone branches are not evidence that their feature is unmerged; compare ancestry to main and merged PRs. No branch was deleted or rewritten.

| Branch | Exact head |
|---|---|
| `docs/ten-part-connection-first-roadmap-2026-11-13` | `e371d2a11753bbfb89303bc75648783c8c098273` |
| `governance/product-tree-mission-gate` | `c35025345d275987e8e0a49f2cce1b0f947d9f0e` |
| `governance-master-roadmap` | `fba5dec2b3ebb5b68ea2e139989c9d46fccd978c` |
| `main` | `3416e184ae78a61c2fd5cc4a89161998b9dd6943` |
| `mvp/plan-01` | `95c86297fb6a7334e24e885b95f4bbea62800ab0` |
| `spike/hywe-headless-bridge` | `2954647acdb14a7468ef1c1a9c34f834c7b9d37b` |
| `spike/hywe-plan-geometry` | `ab6b48c90fdf946938bfed70ed3a6ff9bc404ff4` |
| `wp01-02-foundation-identity` | `43b2d886fe0092a74355e9c32617952e82b4bb74` |
| `wp01-03-engineering-numerics` | `71cf762a9efbd4172d1b6cffa843e19c6a03297c` |
| `wp01-04-project-site` | `cc50bde0f4dd68bfe077376f7981c120d3fd8c76` |
| `wp01-05-geometry-contracts` | `92daa310fa9d2989acf172f5c03b73e81e434081` |
| `wp01-06-element-contracts` | `3bc775b97eb0d59e1ef87501c8c24c95523d2a9b` |
| `wp01-07-agent-job-contracts` | `91c867e73236c325b04a8bdfa3705d176be0dd75` |
| `wp01-08-artifact-contracts` | `2eb05580628b64f701ad977db131e8fbd8bf3c7f` |
| `wp01-09-verification-contracts` | `22b1330e7c957c54e8e73862380d29c588db3f8c` |
| `wp01-10-foundation-integration` | `3df3217c6e79f410916c2092a9b6a9687b9cd79d` |
| `wp02-01-cloud-smoke` | `f9953b0e5eb555ce76416985bdd072af5c11f128` |
| `wp02-02-dxf-input` | `4d12b4fcb1a8434f21390856c4d7fd87d062ffad` |
| `wp02-03-user-dxf-input` | `30f9dcbd573c1d5f7879f30aecf5886649ed5109` |
| `wp03-01-local-web-dxf` | `f8a82005a4d67800a1ac2040c6c197ef9a771ed7` |
| `wp03-02-web-dimension-review` | `f2d3bf58abd4ca22986322ba141c0abe341bc9f7` |
| `wp03-03-mvp-drawing-assistant` | `e2c3ba432c370d2731d70b4fe5c3e8e3c957701c` |
| `wp04-01-dxf-geometry` | `2a33cce702853aa445dac3ea603665e3bb3918c8` |
| `wp04-02-dxf-polylines` | `6ab7f03cd539dc5d0c109c7b464df3a24d92040c` |
| `wp04-03-multidisciplinary-blueprint` | `3645489f66cfddaae59cc0b7417c151889ac5609` |
| `wp04-04-raw-cad-evidence` | `b046bd994f7c289e9329d53392e7419a5493df29` |
| `wp04-05-cad-coordinate-transforms` | `2e0e4d6711aee78bc9fb55a64a74da3cd9c74d30` |
| `wp04-06-dxf-dimensions` | `de56907f3d9f01e8fec891839818c2fdaefe3c9a` |
| `wp04-07-dimension-line-crosscheck` | `6150bf86f64d78f9ca20baaa59cfe6674d2c1b0f` |
| `wp04-08-architecture-structure-check` | `f5026a2f9337348808a81a9384be04b7304efa1f` |

## Complete physical tracked tree before this mission

Generated by `git ls-tree -r --name-only 3416e184`; tracked files only, not local environments, downloaded upstream repositories, caches or proposed directories. All 130 baseline files are listed. Logical ten-module mapping is in SYSTEM_ARCHITECTURE; a physical directory count is not a module count.

```text
.github/workflows/cloud-smoke.yml
.github/workflows/dxf-browser-acceptance.yml
.github/workflows/dxf-column-crosscheck.yml
.github/workflows/dxf-crosscheck.yml
.github/workflows/dxf-dimensions.yml
.github/workflows/dxf-evidence.yml
.github/workflows/dxf-file-job.yml
.github/workflows/dxf-input.yml
.github/workflows/dxf-inspection.yml
.github/workflows/foundation-ci.yml
.gitignore
.python-version
AGENTS.md
README.md
docs/MASTER_ROADMAP.md
docs/agent-job-contract.md
docs/architecture-boundaries.md
docs/artifact-provenance-contract.md
docs/cloud-smoke.md
docs/drawing-intelligence/architecture.md
docs/drawing-intelligence/cad-entity-coverage.md
docs/drawing-intelligence/column-crosscheck.md
docs/drawing-intelligence/dimension-line-crosscheck.md
docs/drawing-intelligence/dimensions.md
docs/drawing-intelligence/discipline-matrix.md
docs/drawing-intelligence/engineering-checks.md
docs/drawing-intelligence/raw-evidence.md
docs/drawing-intelligence/research-references.md
docs/drawing-intelligence/transforms.md
docs/dxf-file-job.md
docs/dxf-input.md
docs/dxf-inspection.md
docs/dxf-polylines.md
docs/element-relationship-contract.md
docs/engineering-numerics.md
docs/foundation-data-contracts.md
docs/foundation-release-contract.md
docs/geometry-contract.md
docs/project-site-contract.md
docs/verification-evidence-contract.md
docs/web-dxf-mvp.md
docs/web-dxf-review.md
frontend/app.js
frontend/index.html
frontend/style.css
gateway/__init__.py
gateway/dxf_column_job.py
gateway/dxf_crosscheck_job.py
gateway/dxf_dimension_job.py
gateway/dxf_evidence_job.py
gateway/dxf_file_job.py
gateway/dxf_input.py
gateway/dxf_inspection_job.py
gateway/dxf_web_app.py
gateway/fixtures/architecture-columns-r2000.dxf
gateway/fixtures/column-crosscheck-settings.json
gateway/fixtures/dimension-line-crosscheck-r2000.dxf
gateway/fixtures/dimensions-r2000.dxf
gateway/fixtures/multi-line.dxf
gateway/fixtures/rectangle-r2000.dxf
gateway/fixtures/smoke.dxf
gateway/fixtures/structure-columns-r2000.dxf
gateway/fixtures/symbol-evidence-r2000.dxf
gateway/fixtures/transforms-r2000.dxf
gateway/smoke_job.py
pyproject.toml
schemas/foundation/1.0.0/serialization.schema.json
schemas/foundation/1.0.0/validation.schema.json
src/building_ai/__init__.py
src/building_ai/contracts/__init__.py
src/building_ai/contracts/agents.py
src/building_ai/contracts/artifacts.py
src/building_ai/contracts/elements.py
src/building_ai/contracts/evidence.py
src/building_ai/contracts/geometry.py
src/building_ai/contracts/jobs.py
src/building_ai/contracts/project.py
src/building_ai/contracts/schema_export.py
src/building_ai/contracts/site.py
src/building_ai/contracts/verification.py
src/building_ai/drawing/__init__.py
src/building_ai/drawing/cad_transforms.py
src/building_ai/drawing/column_crosscheck.py
src/building_ai/drawing/crosscheck_dimensions.py
src/building_ai/drawing/discipline_catalog.json
src/building_ai/drawing/extract_dimensions.py
src/building_ai/drawing/extract_evidence.py
src/building_ai/drawing/inspect_dxf.py
src/building_ai/foundation/__init__.py
src/building_ai/foundation/coordinates.py
src/building_ai/foundation/identifiers.py
src/building_ai/foundation/time_utils.py
src/building_ai/foundation/tolerances.py
src/building_ai/foundation/units.py
src/building_ai/foundation/versioning.py
tests/test_artifact_integrity.py
tests/test_cloud_smoke.py
tests/test_column_crosscheck.py
tests/test_contract_agents.py
tests/test_contract_artifacts.py
tests/test_contract_elements.py
tests/test_contract_evidence.py
tests/test_contract_integration.py
tests/test_contract_jobs.py
tests/test_contract_project.py
tests/test_contract_relationships.py
tests/test_contract_schema_registry.py
tests/test_contract_site.py
tests/test_contract_verification.py
tests/test_drawing_discipline_catalog.py
tests/test_dxf_crosscheck.py
tests/test_dxf_dimensions.py
tests/test_dxf_evidence.py
tests/test_dxf_file_job.py
tests/test_dxf_input.py
tests/test_dxf_inspection.py
tests/test_dxf_polylines.py
tests/test_dxf_transforms.py
tests/test_dxf_web_app.py
tests/test_dxf_web_crosscheck.py
tests/test_foundation_coordinates.py
tests/test_foundation_identifiers.py
tests/test_foundation_time.py
tests/test_foundation_tolerances.py
tests/test_foundation_units.py
tests/test_foundation_versioning.py
tests/test_geometry_points.py
tests/test_geometry_shapes.py
tests/test_package_smoke.py
uv.lock
```

## Technical evidence, limits and debt

| Finding | Evidence | Disposition in this mission |
|---|---|---|
| README described only 01.1; roadmap intro 44d1e76 / 400 tests | baseline README and MASTER_ROADMAP at 3416e184 vs main CI 43412346044 | Update to 538 main baseline, retain old runs as history |
| 03 section said no UI; 04 section only LINE; 04.8 IN_REVIEW although #24 merged | main gateway/dxf_web_app.py, frontend/, drawing/; main commit names #24 | Align summaries and mark only 04.8 DONE; broad P items stay planned |
| Schemas described as future; 01.6 misnamed building model | baseline boundaries/project-site-contract vs schemas/foundation/1.0.0 and contracts/elements.py | Correct prose only; keep public contracts/imports unchanged |
| providers/exporters ownership used ambiguous bare paths; foundation omitted | baseline boundaries vs actual src and #29 source tree | Qualify target paths and keep same module owners |
| #12 has multiple state/ledger docs and stale allowed_missions locks | pinned #12 AGENTS/project-state.json blocks 03.1/04.1, now already merged | Do not adopt that policy or copy it. One MASTER_ROADMAP; new state is an index, architecture is a companion. Rework #12 only in separately reviewed governance task |
| #26 corrects vision but overlaps roadmap and adds Revit execution plan | its three-file diff at e371d2a1 | Preserve single chat/Coordinator and future targets; execution plan is proposal, not connector evidence |
| #25 green software checks do not settle user acceptance | #25 docs/drawing-assistant.md and #26 snapshot of reported usability issues | Record IN_REVIEW, not accepted general AI/CAD; no new UI implementation |
| HYWE connection confused with native CAD suitability | #27/#28 reports, native geometry and CI | ADR 004: real connection PASS; strict native repair REJECTED, standalone engine UNSUITABLE for tested scope |
| Product MVP evidence lives only on #29 | #29 typed model, independent readback evidence and CI | ADR 003 records bounded selection; IN_PR, not main/DONE |
| Job composition inside design/plan_job.py in #29 vs future application layer | pinned #29 source | Deferred adapter review: reuse CLI/model ports, move no imports now; keep orchestration 02 and engine 08 distinct |
| Different dependency/test environments | main pyproject/uv.lock; #28 isolated lock; #29 optional plan + isolated evaluation lock | No dependency additions here; 538, 544, 40, 568 and upstream 16/36 are different suites, never an aggregate baseline |
| Artifact expiry vs durable knowledge | main 1-day retention; spikes/planner 7 days | Preserve run links, source pins and committed small summaries; regenerate expired full files from pinned commands |
| General building/engineering quality not yet measured | bounded raw/candidate checks and #29 explicit Brief | No code compliance/architecture-quality claim; no architectural brain, site analysis, BIM or structural engine built |

### Research and MVP observations

- **SPIKE-HYWE-01:** actual Python→JSON→.NET10→Core→JSON bridge; headless Core/Tree build and repeated bytes. Connection PASS / geometry LIMITED. [Implementation run 43837940108](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108), #27 pinned README and committed evidence. Four rectangle spaces/79 owned cells; courtyard/two levels seven spaces/118 cells. Cell-centre containment and logical adjacency are not physical doorway/vertical-access acceptance.
- **SPIKE-HYWE-02:** [implementation run 43843481296](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296): 40 geometry tests; native area-safe repairs rejected for lost/point-only contacts. Old/new Z mismatch, Size vs ownership and Web integer/float/parity conventions are documented in #28. Alternative Voronoi metric is diagnostic, not repaired native output. UNSUITABLE as standalone engine at pin e7f394c under the stated no-invented-area/contact constraints.
- **MVP-PLAN-01:** [implementation run 43863930500](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43863930500) at 61f9fa2: 568 tests in 19.84s, schema/Ruff; real JSON/SVG/DXF, independent geometry/readback, comparison and edit/Diff/Undo. Final #29 head CI is linked above. [Committed five-pair recheck](https://github.com/alirezamizbani/building-ai-studio/blob/95c86297fb6a7334e24e885b95f4bbea62800ab0/docs/plan-mvp/evidence/ci-verification.json): archive hash, all file hashes, geometry/DXF pairs, repeated model/SVG bytes and restored baseline verified. Minimum MVP_PASS, three options PASS, Undo PASS remain separate **branch-level** results. This audit reads those committed records; it does not rerun the engines or certify professional plans.
- Selected OR-Tools + Shapely + existing ezdxf; public native capability probes are different inputs, not an equal-Brief benchmark. FloorPlan6 apartment FEASIBLE but house UNKNOWN in CI (local successes also recorded); Concept supplied-JSON check/build succeeded. Upstream tests 16 + 36 are selected suites only. Licenses/isolated dependencies in ADR 003 and #29 engines.md.

## Open-PR reconciliation proposal (no merge performed)

| PR | Overlap / risk | Human review disposition proposed |
|---|---|---|
| #12 | AGENTS/README; absent-on-main SYSTEM_TREE/EXECUTION_LEDGER/project-state; stale gate allowlist; mergeable=false | Reconcile or supersede duplicated prose against this canonical map; evaluate mission-gate code/security separately, regenerate policy from accepted state. Never blindly merge locks |
| #25 | MASTER_ROADMAP; UI/gateway/Windows acceptance still unresolved | Review actual user flow, retain green software evidence, reconcile its ledger entry. Choose accepted UI surface before a plan adapter |
| #26 | MASTER_ROADMAP and future vision; currently draft | Reconcile useful vision into single official roadmap, link proposal docs; do not infer live AI/Windows capability |
| #27 | MASTER_ROADMAP; isolated .NET spike and tests | Review as optional research, not mandatory production prerequisite |
| #28 | Stacked on #27; roadmap and inherited #27 files in main diff | Review its incremental diff against #27. If #27 is accepted, explicitly reconcile base/ancestry; if not, preserve evidence without importing the stack into product |
| #29 | README/MASTER_ROADMAP; new optional dependencies/model/export checks | Prioritize bounded MVP review, license boundary and all three acceptance flags. Preserve imports/contracts and reconcile docs before any authorized merge |
| ARCH-TREE-01 | README/AGENTS/roadmap/boundaries overlap with above | Docs-only reconciliation; does not silently incorporate their code or mark their missions DONE |

GitHub's mergeable flag does not identify all semantic overlaps. These intersections came from `git diff --name-only main...<head>` and content review; no speculative conflict resolution, merge simulation or rebases were applied to prior branches.

## Validation and final review evidence

Baseline before edits: cached locked Python 3.12 environment, `uv sync --locked --offline`; schema check verified 2 catalogs/17 models, Ruff passed, **538 tests passed in 23.92s**. Existing loopback HTTP tests ran with the environment permission needed to bind a local socket. No new third-party dependency was introduced. Post-edit results, documentation link checks and review PR/CI are recorded below after execution.

Post-edit verification on this branch: **538 tests passed in 21.25s**, Ruff passed and 2 Schema catalogs / 17 models verified. Commands: `uv run --no-sync python -m building_ai.contracts.schema_export --check`, `uv run --no-sync ruff check .`, `uv run --no-sync pytest -q` (using the existing locked cached environment), `git diff --check`. A dependency-free Markdown scan checked 79 local file/heading links across all 39 Markdown files; a separate comparison confirmed every historical mission ID and all ten numbered sections were preserved. Section display names were aligned with the requested ownership vocabulary without dropping responsibilities. All source/imports, schemas 1.0.0, dependency manifests/locks, fixtures and workflows are unchanged. Only root AGENTS/README and Markdown under docs are included.

Deliverables: updated six existing entry/knowledge documents; PROJECT_STATE (restart index), SYSTEM_ARCHITECTURE (AS_IS/TO_BE and six layer decisions), this evidence/conflict audit, Actions review, five versioned ADRs. Review PR and actual CI links follow after creation. The mission stops at review; the next Studio adapter is not implemented.

Review delivery: [PR #30](https://github.com/alirezamizbani/building-ai-studio/pull/30), base main `3416e184`, branch `architecture/arch-tree-01`. Implementation commit `f6a949c0cd67b2ad1af5f3b5bb6aeddab060530d` passed [Foundation run 43869285823](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43869285823): job logs confirm **538 passed in 20.22s**, schema and Ruff successful. [Cloud Smoke on the PR](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43870085373) also succeeded. This follow-up only records review/evidence links; final-head checks remain visible on [PR checks](https://github.com/alirezamizbani/building-ai-studio/pull/30/checks). No earlier PR was merged or modified. This mission remains IN_REVIEW and implementation stops here.

Final review follow-up: [vision preservation and actual independent no-history agent recovery](ARCH-TREE-01-FINAL-REVIEW.md) records 7/7 recovered answers, the missing direct product-vision detail corrected from #26, a PR-count clarification and validation. This extends the same ARCH-TREE-01 review, not a new mission or merge approval.
