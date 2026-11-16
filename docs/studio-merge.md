# STUDIO-MERGE-01 — controlled merge checkpoints

This is the pre-#32-merge checkpoint, not a claim that an unexecuted final-main
acceptance passed. The final merge SHA and current-main runs are recorded in
[PR #32](https://github.com/alirezamizbani/building-ai-studio/pull/32); recheck its
live merged state and the exact SHA's Actions before treating Windows as IN_MAIN.
No new product feature, engine, dependency or public contract is introduced here.

## Completed: Studio in main

User explicitly authorized sequential squash merges of #31 then #32, each gated
by current acceptance. #31 head a7047b74aea512fdd6b478a836e036806bac439a was clean,
597 zero-skip tests/Ruff/Schema/browser passed and its downloaded artifact was
re-read. [#31](https://github.com/alirezamizbani/building-ai-studio/pull/31) is now
squash-merged at **64d43b509dc12c27bf5438d8e7279cc3d274a796**; its tree exactly
equals the reviewed head (no source or file lost).

Actual runs on that main: [Foundation43919589126](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919589126),
[full planner43919681753](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919681753)
(**597 passed in34.09s, zero skips**, Ruff/2 Schema catalogs), and manually dispatched
[Studio43919686562](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919686562)
(real browser,21 API cases,3 views,23 downloads,4 DXF readbacks, sample version/Diff,
invalid Brief and native UNKNOWN/INFEASIBLE). All passed before changing #32.
[Main Studio artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43919686562/artifacts/14254386033)
was downloaded: SHA256 f648d75098aa388e518c7372fe4921a50a4b6c5cbf5a92ca937db587c4c6d8b0;
all46 Manifest hashes and independent readback passed.

## Windows history reconstruction

Old #32 head: cd6373939e8aeaac895016149e572a924ff1e916; old base:
a7047b74aea512fdd6b478a836e036806bac439a. Because the squash main64d43b5 tree
exactly equals that old base, the aggregate Windows-only patch against either base
is byte-identical (SHA256 **8b86c077c873d0099092c1d64666ac2ef101c7d8b8f80da17e83de0e5838e54d**).
It contains19 Windows/runtime/test/evidence/necessary-document paths, not #31's
frontend/gateway additions a second time. Applying it on64d43b5 with --index --check
succeeded without conflict. Resulting tree **3c2f0464d3956be0709a892b5f730b39cc04e2c4**
exactly equals old accepted #32. Rebuilt commit029babc has only main64d43b5 as parent;
subsequent changes are this merge checkpoint and necessary state documentation.
Old head is retained in this record; branch update uses an exact force-with-lease.

No solver/model/history/export/verification/contract/lock/fixture/frontend code
changes were made during reconciliation. No PR #25 or other proposal is changed.
#32's base becomes main, with only the Windows delta and this necessary merge
record. It must pass real Windows66 selected tests/zero skips, Linux598/zero skips,
Ruff/Schema, old/new browser, Job Objects/tree cleanup,3 plans/DXF/Diff/negative
outcomes again before its authorized squash. Repeat Windows/full Linux/Studio
on the resulting main SHA; any failure or unexpected conflict stops this mission.
The live final results belong to the same #32 delivery record, not a third PR.

## Product and operating limits stay explicit

Studio supports the bounded rectangular one-floor concept Brief, actual jobs,
three verified10×8 alternatives, canonical dimensions/areas, JSON/SVG/DXF/report
downloads and real backend sample version/Diff. Interactive editing/Undo remains
DEFERRED with Undo disabled. Architectural quality NEEDS_DESIGN_REVIEW; north,
windows/daylight/furniture/codes UNVERIFIED. Model05 remains authoritative.

Windows: job commit4GiB, aggregate userCPU45s (native scheduling/accounting
granularity),60s parent wall; suspended start/verified Job membership, whole-tree
termination/kill-on-close. Address-space/per-file hard quotas are not claimed on
Windows. Linux keeps existing rlimits. See [Windows resource evidence](plan-windows.md).
Actions is bounded batch infrastructure, not permanent hosting or app control.

After #32 is merged and its exact main accepted, update a clean local checkout to
that main, install64-bit uv/Python3.12 and use Chrome as appropriate:

```powershell
git switch main
git pull --ff-only
uv sync --locked --extra plan
uv run --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765
```

Open <http://127.0.0.1:8765/plan/>. Generate, inspect, download; Ctrl+C closes the
session and removes temporary jobs. Windows Server2022 CI is not a test on the
personal Windows10/11 laptop: generation/download/error/stop/resources must still
be checked there. No EXE, AI brain or Revit/AutoCAD/ETABS/SAFE connector is added.
Stop after the authorized merges and current-main verification; no next mission.
