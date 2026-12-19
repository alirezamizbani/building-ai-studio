# Software reconciliation 04 — 2026-11-30

Baseline 51a4d4f: 633 tests and 9 workflows passed. Frozen master unchanged. Incremental migration, not wholesale rewrite: https://martinfowler.com/bliki/StranglerFigApplication.html and https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig . SQLite transactions: https://www.sqlite.org/atomiccommit.html .

| Audit issue | Implemented scope | Open |
|---|---|---|
| SW02/03/09 | Allocation, zoning and subdivision run in the existing bounded PlanProcess mechanism, shared short admission lock, 20-second outer wait, no unrestricted fallback. | Full async job lifecycle, cancellation, durable resource ledger and filesystem/network sandbox. |
| SW04/07 | Versioned discriminated worker requests, request hash, independent server readback; separate solver instance compiler and verifier, negative omission/tampering tests. | Complete typed result/evidence registry and official benchmark. |
| SW05/12 | Opt-in SQLite immutable study snapshots, SHA-256, version, restart and corruption tests, history API and UI. | Editable project restoration, version migration, undo, retention and backup. |
| SW01/08 | Shared typed metric spatial read model, level-scoped identity, child-parent reference; general IDs scoped to study and P. | Unified writable canonical building model, physical elements and revision-stable identities across changed P. |
| SW06/10 | Dedicated execution, contract, archive and spatial-view modules; general and child views use the same metric snapshot. | Further PlanService/plan.js decomposition and central state/transaction model. |
| SW11 | Local Qwen retained unchanged. | Model registry and real-model quality tests. |

The outer wait bound excludes process setup/cleanup. HTTP is still synchronous. Process confinement is not a complete security sandbox. Archive stores evidence, not editable projects; old references do not resume execution after restart. Hashes detect accidental corruption, not malicious rewriting of payload and hash. No external API.

## Opt-in local history

```powershell
uv run --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765 --project-store "H:\alie\Building-AI-Studio\Outputs\study-history.sqlite3"
```

Open http://127.0.0.1:8765/plan/ and expand study history. Parent directory is created when necessary. Without the option, archive is disabled; legacy CAD jobs remain ephemeral.

## Acceptance
Use exact commit-specific GitHub Actions evidence. No official benchmark was run. No master gate closure, professional design approval, local H/Git reconciliation or actual Qwen validation is implied. Next: durable unified project graph, common isolated job coordinator, physical circulation and creative strategy compiler, verified editing and controlled learning.
