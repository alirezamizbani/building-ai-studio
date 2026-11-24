# ARCH-BRAIN-03A — PARTIAL / IN_REVIEW

Draft [PR45](https://github.com/alirezamizbani/building-ai-studio/pull/45), dependent on PR44; no merge.

2026-11-24. Dependent branch feature/arch-brain-03a from unmerged PR44 f94280e0fe73748b0b33fa2d294a7b529550d5ad. Fresh GitHub checks:PR41/43/44 open/unmerged. No merges. Existing24-entry Registry and protocol1.0 reused; no UI/05 model/OR-Tools/AutoCAD implementation change.02 owns transient transport and bounded backend workflow. Public17-model schemas unchanged.

## Qwen actual execution, not hello

Existing model root H:/alie/AI-Models/Ollama. All six manifest-referenced blobs present at exact expected sizes; model blob5,225,374,496bytes. Existing11434 /api/tags returns zero models. The stored user OLLAMA_MODELS already points to H, but existing server.log startup field explicitly recorded C:\Users\dada\.ollama\models. Thus a previously running process retains its old model root; this is not missing weights. We did NOT restart/reconfigure the global app or edit C. A transient process with explicit OLLAMA_MODELS=H resolves qwen3:8b and qwen2.5-coder:7b. No model pull performed. An initial discovery attempt failed because the filtered environment omitted required Windows SystemRoot; preserving that variable fixed Winsock initialization. No security setting was changed to fix it.

Opt-in operator runtimes.json adds qwen_local:{ollama:<existing binary>,models:<existing H root>}. Existing EngineService/worker launch explicit JSON-line hello/status/capabilities/run_sample. Worker starts an owned transient loopback11435 Ollama process, cloud disabled, no inherited credentials/user settings, HOME/APPDATA/TEMP under H job output. It refuses an occupied port; does not use another/global server. Each operation closes its owned server; parent Windows Job reaps descendants.12GiB aggregate committed-memory cap,240aggregate CPU seconds,130wall seconds for this engine only; six old engines retain2GiB/25CPU/40wall. Model runs CPU,num_gpu0,num_thread6,context2048,predict80,seed42,temperature0,keep_alive0. No parallel neural models. Generated temporary home/keys excluded from artifact manifests and never redistributed; reports contain no auth data. This is a bounded trusted Ollama/model path, not a filesystem sandbox for arbitrary project code.

Actual Studio HTTP POST /plan/engines/probe -> Qwen, runbd89e1f7b84d4fe5a93f5426d1a8191c:
- Ollama0.40.16; qwen3:8b,8.2B,GGUF,Q4_K_M.
- Model ID500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41.
- Actual raw response:{"width_m":10,"height_m":8};20generated tokens,done=true,done_reason=stop.
- Generation11.317s including4.876s loading; combined four protocol-frame time30.952s.
- Windows Job peak committed5,887,053,824bytes (~5.48GiB, not RSS);51.422s user CPU+11.047s system CPU;84total processes including Ollama startup/discovery descendants;0active after cleanup.
- GPU generation disabled; existing unrelated GPU usage~7643MiB before test. Peak per-process VRAM NOT_MEASURED, not claimed zero from measurement.

Evidence H:/alie/Codex-Outputs/ARCH-BRAIN-03A/studio-qwen.json, existing-server-root.json, asset-check.json, process-models.json. Raw frames, request/response and logs H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-03A/qwen_local/<run_id>/, including artifacts/ollama-request.json and ollama-response.json. A prior direct Backend service probe also executed the model; it is separately recorded, not substituted for HTTP acceptance.

## Real two-engine workflow

Text2Floorplan not safely runnable yet, so the explicitly permitted smaller chain is Qwen→Shapely. gateway/neural_chain.py is a bounded02 workflow using the same EngineService, not a second Coordinator/protocol. Copy only numeric width_m,height_m from actual generated JSON; the _m names carry metres. The model omitted the requested separate unit field; we did not insert it. Any supplied unit other than m, unknown fields, nonfinite/out-of-range dimensions or handshake-only record are rejected. No code/tool instruction from Qwen is executed.

Those values become the payload of the same protocol validate operation to a real separate Shapely worker. Returned source_dimensions10/8, polygon coordinates0,0→10,0→10,8→0,8,valid=true,area80m². Both request IDs, run IDs, raw source and transferred payload are retained in H:/alie/Codex-Outputs/ARCH-BRAIN-03A/workflow.json and linked raw exchanges. This is dimension interpretation and polygon validation, NOT floorplan/neural architectural geometry generation, regulation or CAD quality acceptance.

## Text2Floorplan: BLOCKED, no new model execution

Existing H source/env/checkpoint/CLIP remain preserved. Job Object bounds resources but cannot restrict reads of same-user personal files. No new inference was run and ARCH-BRAIN-01 output is not counted as current success. Docker executable absent; wsl --list --quiet returned an install/help stub (exit1), not a usable distribution. No supported prepared filesystem isolation was found.

Proposed Windows solution: an AppContainer/approved separate restricted identity; copied Python/runtime/source on H read-only, existing weights/CLIP read-only, only per-job H output writable, no network capabilities. Before loading torch, perform canary negative tests for read/write outside grants and a positive test for allowed input/output; deny-by-default and fail closed. Microsoft AppContainer isolation docs:https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation . Do not claim environment variables, HOME redirection or Job Objects prove filesystem isolation.

This is NOT implemented/verified here. Creating the AppContainer profile involves Windows-managed profile/security state; explicit H ACL grants and runtime compatibility verification are needed. There is no supported preconfigured H-only sandbox in this session. No blanket C permissions, security disabling, new Windows identity/profile, WSL install or ACL change was performed. A separately agreed isolation setup (including unavoidable Windows-managed profile state) is the next prerequisite. The existing external project adapter remains disabled for this new protocol.

## Other engines / install readiness

Only metadata queried, no new model/dataset/env installed:

| Engine | Code / weights | Required download / readiness on RTX3060 12GiB |
|---|---|---|
|FLOORA0.6B|Apache2 / Apache2; datasetODbL|weights1,767,672,032bytes (~1.77GB), tokenizer/runtime extra; isolated inference plausible but NOT_TESTED; approval required|
|FLOORA1.7B|Apache2 / Apache2 card checked83cae06a9bb26ca1526025c0a168fce5dfb26d9a|two weight shards5,649,209,784bytes (~5.65GB), runtime extra; VRAM/headroom NOT_MEASURED; approval required|
|HypergraphFormer|code grant UNVERIFIED; HF adaptersApache2|HF repository storage2,688,442,086bytes across several LoRA checkpoints, NOT a download estimate; needs selected adapter+base model; size/hardware total UNVERIFIED; license/runtime blocker|
|LayoutGen|candidate identity/code license UNVERIFIED|not a standalone pretrained model; local LLM/Z3/RAG framework; download size UNKNOWN, no install until identity/license clear|
|HouseDiffusion|research/noncommercial code+weight terms|pretrained weight availability/size UNKNOWN; RPLAN access and isolated legacy runtime needed; no training permitted here|
|House-GAN++|research-only grant, independent data terms|weights/input dataset absent, size UNKNOWN; legacy PyTorch runtime; not newly tested|
|RoomFormer|MIT code; separate checkpoint/data grant UNVERIFIED|scan reconstruction, not text generation; legacyCUDA/compiled ops and input density maps required; archive size UNKNOWN; not newly tested|

Exact current HF revisions/files/sizes in install-readiness.json; storage and actual weight-file sums explicitly separated. Other24-entry Registry items retain reviewed code/model/data distinctions from PR44. Existing six light paths were each actually rerun and all SAMPLE_OK, saved six-regression.json. No paid API, cloud model, retraining, fine-tuning, dataset download or simultaneous heavy-model load.

## Validation and standalone command

75 related tests passed (3known POSIX-only resource tests excluded on Windows);13 focused chain/protocol tests subsequently passed after added bounded-transfer cases (not additive to claim a suite total). Ruff and public schemas pass. Native Windows process probes and old Studio/AutoCAD contracts included. Actual AutoCAD, new local browser render/click and Codex-closed test NOT_TESTED; no UI files changed. Final CI evidence in dependent Draft PR, no neural weights on hosted CI.

```powershell
Set-Location H:\alie\Projects\building-ai-arch-brain-01
$env:PYTHONUTF8='1';$env:PYTHONDONTWRITEBYTECODE='1'
$env:TEMP='H:\alie\Work-Cache\tmp';$env:TMP=$env:TEMP
.\.venv\Scripts\python.exe -B -m gateway.dxf_web_app --plan-studio --port 8773 --engine-output H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-03A --engine-config H:/alie/Codex-Outputs/ARCH-BRAIN-03A/runtimes.json
```

Existing endpoint and protocol, no UI redesign. Backend-only repeatable chain:
`.venv/Scripts/python.exe -B -m gateway.neural_chain --runtimes H:/alie/Codex-Outputs/ARCH-BRAIN-03A/runtimes.json --output H:/alie/Building-AI-Studio/Outputs/ARCH-BRAIN-03A-repeat`
Do not start two servers on the same port or concurrent transient Qwen workers. Original11434 remains untouched/empty; temporary11435 exits after work. Persistent Studio8773 idles without a loaded neural model.

Outcome PARTIAL: Qwen neural generation and two-real-engine data exchange PASS; Text2Floorplan new protected protocol execution BLOCKED, four-engine chain NOT_TESTED. Next: approve/provision and negatively test filesystem isolation for the existing H Text2 runtime; no weight download needed.
