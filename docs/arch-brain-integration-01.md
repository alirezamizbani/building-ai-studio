# ARCH-BRAIN-INTEGRATION-01 — IN_REVIEW / PARTIAL

Draft [PR43](https://github.com/alirezamizbani/building-ai-studio/pull/43), base PR41; no merge.

2026-11-24. Branch `feature/arch-brain-integration-01`, explicitly dependent on
PR41 `integration/final-stabilization-04` at `4e52bfb085898746eadae51cf0513da2a57c313b`.
GitHub main observed `d3dec60599a558304c089347352204d129c878fd`; PR36–41 all open,
PR38–41 draft. No previous branch, main, PR, drawing or Codex configuration changed.
This is a review candidate, not a merged/production architecture brain.

## Ownership and bounded decision

- **08** `design/engines.py`: small adapter Protocol, EngineResult and deterministic
  task routing. No second Coordinator, dynamic code imports, council or new software.
  `engine_catalog.json` is packaged metadata with 21 generators, reasoning/retrieval,
  analysis and CAD/BIM tools; code/model/data rights, source revisions, needs, local
  observations and evidence scope are separate. Utility/dataset names are not
  represented as pretrained generators. Unknown rights/identity never enable an adapter.
- **08** OR-Tools wraps the existing `run_job`, canonical model, independent checks
  and exporter without solver changes. Text2Floorplan accepts an injected bounded
  runner and maps actual schema1.0 output; no torch dependency in the product env.
- **05** `ArchitecturalProposal` v`architecture-proposal-01.0` reuses `Space`,
  `Boundary`, ElementRecord and SI geometry. It is an explicitly partial research
  proposal, **not** a weakened/renamed BuildingPlan. Public17-model schema1.0.0,
  PlanBrief, BuildingPlan and ChangeSet stay unchanged. IDs are artifact-scoped,
  deterministic for the same raw bytes; cross-generation identity matching is not claimed.
- **10** verifies polygon validity/overlap, counts/references, opening width/host
  alignment and exterior-rooted door graph. Rejected proposals have no preview.
  This is a geometry gate, not accessibility/code/construction approval.
- **02** local CLI owns fixed argv, reviewed external source paths, offline HF,
  six CPU threads, 180s wall/240s aggregate CPU/4GiB Windows Job Object limits.
  It reuses PlanProcess and fails closed if confinement fails. No model-provided
  command is executed. This is resource/lifetime confinement, **not** an OS filesystem
  or network sandbox; only run explicitly reviewed source/models as the normal user.
- **03/02** a small link in the existing Studio opens a read-only research view.
  Startup `--engine-result` selects one local result; no HTTP inference, arbitrary
  path loading, prompt-to-shell or AI-to-AutoCAD route is added. SVG is regenerated
  from validated geometry in memory, source labels escaped, existing CSP retained.

## Actual local evidence

All new code, environments, source copies, caches and outputs are on **H**.
The installed base Python3.12.14 and uv executable on C are used read-only;
existing C projects/launchers/profiles/authentication are not relocated or edited.
Product locked dependencies were installed in its new H venv (~79MiB wheels).
Text2Floorplan H venv was created with the same base interpreter and a separate
copy of already installed packages; no model/CLIP weights were downloaded.

Product checkout: `H:\alie\Projects\building-ai-arch-brain-01`.
External source: `H:\alie\Projects\ARCH-AI-LAB-02B\source`, archived from installed
upstream commit `12d00c17e405e229e5a196c0c90a4d2dd2b14bdf`.
Separate runtime: `H:\alie\Projects\ARCH-AI-LAB-02B\.venv`.
Checkpoint: `H:\alie\AI-Models\Text2Floorplan\flow_matching_best.pth`,193,053,154bytes,
SHA256 `11fe79209c433ec189b1d19b8626c20ff7319b71aac79915b54e570e89a3c6cb`.
CLIP files reused from `H:\alie\AI-Models\Text2Floorplan\clip`.
Code MIT; training datasets and third-party components retain their terms.
No separately verified commercial grant for the supplied flow checkpoint is claimed:
external **private research only**, commercial use **UNVERIFIED**, no weights/source
from that runtime redistributed in this PR. [Official notices](https://github.com/simerionon/Text2Floorplan/blob/7c78ace2e587/THIRD_PARTY_NOTICES.md).

### OR-Tools reference run

`H:\alie\Building-AI-Studio\Outputs\ARCH-BRAIN-INTEGRATION-01\ortools\a8a45e8f67df474bb021d5994b049598`
contains real run/model/DXF/validation/comparison/version evidence from the unchanged
`fixtures/plan_mvp/brief.json`. Registry result **VALIDATED** (not a new AI model).

### Text2Floorplan reference run

Root `H:\alie\Building-AI-Studio\Outputs\ARCH-BRAIN-INTEGRATION-01\text2floorplan\9656e6fa4dc24e25b4069fbf9fbd6509`:

- `raw/floorplan_20261124_145933_805304.png` and `.json`: new actual inference,
  prompt "A small 2-bedroom apartment with 1 bathroom and 1 balcony.", seed42.
- `proposal.json`, `validation.json`, `preview.svg`, `execution.json`, `inference.log`.
- Actual raw JSON SHA256 `622dd3a8caa4b37c3cef2e40f7414649642ed0c5c1185b23e04179ea1921093b`.
- **PROPOSAL_GEOMETRY_PASS**, six spaces,21 source wall segments, six doors
  (one exterior) and five windows, no fabricated elements. Front-door marker is
  not treated as a seventh room; raw railings retained without invented canonical semantics.
- Metres/source pixel `0.05351479972053934`; explicit `(x,y)=(raw_x*s,-raw_y*s)`.
  Zero room overlap, opening-host error0m at tolerance1e-6m, all six rooms graph-reachable.
- Wall-inclusive polygon areas: balcony5.38586,bath3.40460,bedrooms20.42270/19.38501,
  kitchen4.37283,living34.19765m². **These are not clear usable areas.** Source reports
  estimated clear total75.89125m²; its PNG labels/JSON retain those values.
- Actual Windows Job Object:37.156s wall,149.828s user CPU+6.281s system CPU,
  peak aggregate committed memory1,570,422,784bytes (~1.46GiB; **not RSS**),4 processes,
  none active at completion. CPU-only; GPU/VRAM **NOT_USED / not measured**.

### Remaining conversion/quality gaps

No surveyed site polygon, placement/north, explicit six-role PlanBrief/circulation,
canonical Access/Adjacency/window/railing mapping or regulatory approval is supplied.
Gross source room polygons are not canonical clear boundaries. Walls/openings are
upstream deterministic postprocessing of learned rooms, not all neural predictions.
The research preview does **not** establish valid wall volumes, opening clearances,
daylight, furniture, code compliance or support for an arbitrary irregular site.
Kitchen/bathroom clear areas are tight and living/circulation allocation is large.
**BuildingPlan acceptance and AI→DXF/DWG are BLOCKED**, intentionally. Existing
accepted OR-Tools→DXF/AutoCAD path is unchanged. Do not call this full AI CAD integration.

## Catalog and FLOORA

The full machine-readable catalog is `/plan/engines/catalog.json` and
`src/building_ai/design/engine_catalog.json`; each record links its reviewed source
revision. No unknown-license implementation is copied into the product.

FLOORA [code](https://github.com/AutodeskAILab/floora),
[0.6b weights](https://huggingface.co/ADSKAILab/floora-0.6b): Apache2;
model revision3bb3cf51c693a75f9cd2db6d9f984d144b1328a0. HF repository storage~1.77GB
(metadata, not measured transfer). [Dataset](https://huggingface.co/datasets/ADSKAILab/floora_dataset)
ODbL,~27.56GB repository storage; **not downloaded**. This is multifamily
unit/corridor/core massing DSL, not an inside-apartment room planner. No FLOORA
runtime/weights in inspected H model/project roots. Stub adapter fails closed;
there is no claim that inference or conversion is implemented/tested.

For a future separately approved install: use a dedicated H venv/source checkout,
review the custom DSL tokenizer and pinned MODEL_CARD/requirements, estimate only
necessary model files from HF metadata, obtain download approval, then run official
`run_inference.py --model_name_or_path <reviewed-local-weights> --num_prompts 1` offline
with explicitly prepared DSL input. The default official example pulls dataset prompts;
do not run it expecting arbitrary room/site input or permit an implicit full dataset download.
Do not enable `trust_remote_code` before code review. Validate DSL units/polygons in10
before implementing a05 conversion; do not route requests to the placeholder.

HypergraphFormer code grant unverified; LayoutGen requested identity is ambiguous
and the candidate has no license; disabled. HouseDiffusion and House-GAN++ explicitly
restrict commercial/research use; not silently described as unrestricted GPL.
ResPlan helpersMIT/dataCC-BY4 authors' contributions; RoomFormer scan reconstruction,
not generation; HYWE deterministic F# spatial engine, not pretrained neural model.
IfcOpenShell LGPL3 and Bonsai GPL3 are distinct; neither installed/controlled here.
OpenCalque/OpenPlan3D MIT drawing tools are catalog entries, not installed generators.
Qwen3:8b manifest exists on H; current Ollama API answered with an empty model list.
No Qwen generation, global Ollama path change or model pull was performed.
Commercial Finch,TestFit,Higharc,SWAPP,ARCHITEChTURES are research references only;
no proprietary implementation copied or integration claimed.

## Reproduce locally (PowerShell, no Codex runtime dependency)

```powershell
Set-Location H:\alie\Projects\building-ai-arch-brain-01
$env:PYTHONDONTWRITEBYTECODE='1'
$env:TMP='H:\alie\Work-Cache\tmp'; $env:TEMP=$env:TMP
$env:UV_CACHE_DIR='H:\alie\Work-Cache\uv'
.\.venv\Scripts\python.exe -B -m gateway.architectural_job --engine ortools --brief fixtures/plan_mvp/brief.json --output-root H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-INTEGRATION-01/ortools
.\.venv\Scripts\python.exe -B -m gateway.architectural_job --engine text2floorplan --local-config H:/alie/Codex-Outputs/ARCH-BRAIN-INTEGRATION-01/text2floorplan-local.json --output-root H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-INTEGRATION-01/text2floorplan
.\.venv\Scripts\python.exe -B -m gateway.dxf_web_app --plan-studio --port 8771 --engine-result H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-INTEGRATION-01/text2floorplan/9656e6fa4dc24e25b4069fbf9fbd6509
```

Each CLI run creates a UUID output folder; select the printed directory for
`--engine-result`. Local config contains **paths only**, no credentials:
`python`, `source`, `checkpoint`, `clip_dir` all point to the H paths above.
Studio `http://127.0.0.1:8771/plan/`, research view `/plan/engines/`.
No model-selection/generation form or new UI application was created; inference is
an explicit product CLI operation in this bounded first adapter mission.
Do not start a second server on the same port. No AutoCAD changes/launch performed.
Codex-closed manual test **NOT_TESTED**; this CLI does not import Codex/FCC.

## Targeted checks and scope

Evidence directory `H:\alie\Codex-Outputs\ARCH-BRAIN-INTEGRATION-01` holds XML/logs,
environment/hash manifests, research metadata and final report.17→19 new contract tests
cover deterministic routing, unknown/blocked engines, SI/provenance, malformed/duplicate
JSON, extreme coordinates, overlap, owners, dangling/off-host openings, wrong widths,
unreachable rooms, rejected publication and label/SVG injection.
Existing planner/Studio/CAD contract/DXF tests were run with the established Windows
selection (exclude three POSIX `test_real_os_resource_enforcement` cases). The initial
unfiltered run **failed those three** on Windows; they were not changed or passed off
as regressions fixed. Two symlink cases skip under the normal Windows account because
WinError1314; no privilege/security change made. Native Windows Job Object probes9PASS.
Real AutoCAD/DWG and Codex-closed execution **NOT_TESTED in this mission**. Local browser
control unavailable in this chat; HTTP preview and real source PNG verified, browser UI
rendering **NOT_TESTED**. New dual-OS contract CI does not download/run neural weights.

Next bounded step: review and version the missing site/clear-boundary/opening semantics
for **one** real Text2Floorplan proposal before allowing AI-derived CAD. FLOORA execution
is a separate approval after reviewing its DSL and download estimate.

### Final local check results

Locked offline sync PASS; Ruff PASS; unchanged17-model/two-catalog schema check PASS;
final selected regression115PASS/2 privilege skips/3 explicitly excluded POSIX cases;
new adapter contracts19PASS (included in115, not additive); Windows native probes9PASS.
Six actual HTTP routes, including proposal/verification/SVG, returned200 on port8771.
Text2 runtime package metadata records PyTorchBSD3, TransformersApache2, NumPy's
BSD3/0BSD/MIT/Zlib/CC0 components, ShapelyBSD3/GEOSLGPL, Matplotlib's own license,
tqdmMPL2+MIT and HFHubApache2; safetensors metadata lacks a license field, so its
separate upstream license review remains explicit rather than inferred from packaging.
No vendor/model assets or raw generated model output redistributed in Git.

### CI follow-up

Initial headc99ff26 exposed a test collection import-path issue on Linux:
`pytest` executable did not expose the repository-only `gateway` package, whereas
local `python -m pytest` did. Only the new test imports/fixture were adjusted to the
existing portable-CAD `monkeypatch.syspath_prepend(ROOT)` pattern. No product behavior,
security gate, model output or test assertion was relaxed. Final-head CI is recorded
in PR43 and local `ci-results.json`; initial failures remain visible in Actions.
