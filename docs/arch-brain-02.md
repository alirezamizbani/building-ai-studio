# ARCH-BRAIN-02 — IN_REVIEW / PARTIAL

Draft [PR44](https://github.com/alirezamizbani/building-ai-studio/pull/44), base unmerged PR43; no merge.

2026-11-24; branch feature/arch-brain-02; explicitly dependent on PR43 head5499676d33b0765ede0c706f06b15343f6c25dce (PR41/43 still unmerged). No merge or global configuration change. All controllable new environments/caches/artifacts under H:/alie. Installed base Python on C is used read-only.

## Implemented / ownership

08 extends existing registry, internal EngineMessage protocol1.0 and fixed engine operations.24 entries classify trained model, computational engine, library, framework, dataset, service or external application. Code/model/data grants remain separate and unknown rights remain unknown. Added distinct FLOORA1.7B, existing DXF Analyzer and existing AutoCAD adapter entries; no duplicate registry.
02 EngineService launches one real worker at a time using stdin/stdout JSON-lines. Each probe sends hello/status/capabilities/run_sample with unique correlated UUIDs. Incompatible versions and nonempty arbitrary payloads are rejected before engine import/operation; unsupported operations return structured errors. No generic command execution or executable paths from HTTP. Additional solve/validate/query/convert aliases run only documented fixed fixtures. Cancel unsupported at engine level;40s timeout kills/reaps entire worker tree. Windows2GiB Job memory/25s aggregate CPU; same existing PlanProcess with optional stdin, default behavior unchanged. Linux worker CPU/file/address-space limits (2GiB); these are resource limits, not a filesystem sandbox. Wire output and manifests are re-read, artifact paths/sizes/SHA256 checked. Real worker membership in Windows Job verified (venv redirector PID differs from interpreter PID). Sanitized child environment excludes inherited credentials, uses H HOME/TMP and disabled user site. This is NOT OS filesystem/network sandboxing.
03 extends the SAME Engines page with status, type, explicit probe button, last actual request/response, errors and evidence path. No auto model loading; blocked engines disabled. Existing Host/Origin/CSRF/content-length/media rules guard the new opt-in POST endpoint. No new AI→CAD route.05 model untouched. Existing OR-Tools, plan service and CAD adapter reused without design changes.

## Actual proof

Six engines completed real bidirectional hello and actual sample through Studio HTTP→EngineService→independent worker→Studio:

| Engine | Version | Handshake | Sample |
|---|---|---|---|
|shapely|2.1.2|PASS|SAMPLE_OK, run 3571d997a1214eeeb50e50e627d46c9a|
|ezdxf|1.4.5|PASS|SAMPLE_OK, run ababaa5d6606491a8420773760249612|
|dxf_analyzer|1.4.5|PASS|SAMPLE_OK, run f97427d13c784cf5b4b36e843ba63f85|
|ortools|9.14.6206|PASS|SAMPLE_OK, run 187cf40877844c29833dafbe0a71d961|
|ifcopenshell|0.9.0.post1|PASS|SAMPLE_OK, run 836a6bb56a8c4987905e5f6d724b9f80|
|aeclib|0.3.0|PASS|SAMPLE_OK, run fc9372a747fd4d239a9a153bcf9fca10|

The six count includes computational libraries, not six neural models. Two NEW isolated installations: IfcOpenShell0.9.0.post1 (official Windows Python3.12 wheel42,827,327bytes, LGPL3; runtime deps separately licensed), aeclib0.3.0 (Apache2, small wheel). No model/dataset downloaded. Other four use existing locked product environment. IFC creates one IfcProject, saves real sample.ifc and opens it again. aeclib evaluates width100inches→PASS versus20inches→FAIL under its IBC2024 rule; not Iranian regulation or product engineering approval. Shapely validates exact L polygon84m². ezdxf creates/reopens a real line DXF. Existing analyzer reads official repository DXF. Existing OR-Tools executes existing PlanBrief→validated models/DXF. These are real operations, not hello-only claims. Protocol test fixtures are separate from persisted acceptance evidence.

Evidence: H:/alie/Codex-Outputs/ARCH-BRAIN-02/studio-exchanges.json, inventory.json, summary.json, tests.xml/log. Raw per-run requests.jsonl/responses.jsonl/stderr.log/exchange.json and artifacts at H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-02/<engine>/<run_id>/. All recorded failures retained; initial extra PID equality check failed with Windows venv redirector, fixed by actual Job membership plus consistent interpreter PID, without relaxing resource limits.
69 targeted tests PASS,3 existing POSIX resource cases explicitly deselected on Windows. Existing native Windows probes included; original AutoCAD contracts and Studio tests pass. Ruff and unchanged public17-model/two-catalog schema checks PASS. Real AutoCAD/DWG, UI browser click/render and Codex-closed operation NOT_TESTED this mission. Final-head GitHub CI linked in Draft PR; no neural model run in CI.

## Installation / blockers (not hidden)

Text2Floorplan: existing source/env/weights all H and historical ARCH-BRAIN-01 sample preserved. BLOCKED for NEW executable connection: its external runner has resource limits only, not credential/personal-files isolation now required. Prior generated output is not counted as new handshake/sample. Product reviewed dependency workers do not run arbitrary third-party project entrypoints or model-generated code. No claim that sanitized env prevents a malicious program reading same-account files. A separate approved protected account/sandbox is required before enabling research projects.
FLOORA0.6B: absent; code/modelApache2, datasetODbL; ~1.77GB model repository storage, requires weight download approval AND protected runtime.1.7B absent, size/runtime review needed before download. No dataset27.56GB downloaded.
Qwen/Ollama: H qwen3:8b manifest exists; previous API11434 responded with zero installed models. No global OLLAMA_MODELS change, no cloud fallback, no model pull or actual Qwen inference. Dedicated protected local instance needs review; not counted as handshake/model sample.
HypergraphFormer and LayoutGen: repository grant/identity unresolved. HouseDiffusion/House-GAN++ research-only terms, absent model/data and legacy runtime; no unrestricted integration. RoomFormer is scan reconstruction with separate checkpoint/data rights and legacy CUDA deps. HYWE is deterministic F#/.NET10, not a pretrained generator; source/runtime absent in inspected H roots. FloorPlan6 AGPL requires separate application/runtime mapping. OpenCalque/OpenPlan3D MIT, Bonsai GPL3/Blender: no reviewed local runtime, no system installation performed. ResPlan helpersMIT/derived dataCCBY4; no dataset present/downloaded; retrieval planned only. AutoCAD existing adapter preserved but not probed/controlled in this scope.
Research-only useful candidate: official Z3 solver https://github.com/Z3Prover/z3 (MIT; no model/data), relevant to LayoutGen constraints; no new install merely to inflate counts. Finch/TestFit/Higharc/SWAPP/ARCHITEChTURES remain proprietary system references only.

## Independent launch

```powershell
Set-Location H:\alie\Projects\building-ai-arch-brain-01
$env:PYTHONUTF8='1';$env:PYTHONDONTWRITEBYTECODE='1'
$env:TEMP='H:\alie\Work-Cache\tmp';$env:TMP=$env:TEMP
.\.venv\Scripts\python.exe -B -m gateway.dxf_web_app --plan-studio --port 8772 --engine-output H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-02 --engine-config H:/alie/Codex-Outputs/ARCH-BRAIN-02/runtimes.json
```

http://127.0.0.1:8772/plan/engines/ ; don't start a second server on same port.
Local runtimes.json maps ONLY ifcopenshell and aeclib to their H Python executables. No secrets or commands.
Envs: H:/alie/Projects/ifcopenshell-brain-02/.venv and aeclib-brain-02/.venv. Product env unchanged except new code; neural Text2 env remains separate and unchanged. Reproduction dependency versions exported outside repo; not permanent product dependencies.

Overall PARTIAL: protocol and six samples verified; broad neural-model connectivity intentionally blocked, not advertised as completed. Required approvals: protected external runtime mechanism (no security weakening), then FLOORA0.6B weight download budget;1.7B size later. Next bounded experiment: approve isolation for existing Text2 runtime, then reuse its adapter to add a real protocol handshake/sample without downloading any model.
