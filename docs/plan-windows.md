> STUDIO-MERGE-01 checkpoint: #31 is squash-merged at main64d43b5 and that main
> passed597 zero-skip tests plus actual Studio acceptance. #32 is now rebuilt on
> main with the exact same Windows runtime; the original dependent-base snapshot
> below is historical. [Reconstruction/main gates](studio-merge.md) and
> [live #32 final merge/CI](https://github.com/alirezamizbani/building-ai-studio/pull/32).

# PRODUCT-WINDOWS-01 — native Windows confinement and Studio acceptance

Status: **IN_REVIEW / WINDOWS_E2E_PASS**, not merged. Actual windows-2022 execution
and downloaded artifact readback passed; this is not Linux simulation. This dependent branch starts at PR #31 head
`a7047b74aea512fdd6b478a836e036806bac439a`; its PR base is
`integration/product-integration-01`. Main remains fa6217a. #31/#25 are unchanged.

## Implementation and boundaries

02 owns `gateway/plan_process.py` and the Windows-only `gateway/windows_job.py`.
The latter uses native ctypes APIs, no new dependency. Create a non-inherited Job,
set/read back JOB_MEMORY (4 GiB), JOB_TIME (45 user CPU seconds across descendants)
and KILL_ON_JOB_CLOSE; create Python with CREATE_SUSPENDED; assign/read back its
membership; enumerate and resume exactly its single initial thread with documented
Toolhelp/OpenThread/ResumeThread. Failures kill/reap the suspended process. The
worker independently queries actual Job membership and limits before importing
the solver. No cooperative startup gate or unrestricted fallback is used.

A parent wait bounds production wall time to60s and TerminateJobObject kills the
whole tree; closing the Job also kills surviving descendants, including after a
normal root exit or parent loss. Linux keeps CPU45s/AS4GiB/file2MiB rlimits before
heavy imports, a new session and process-group kill/reap. Windows Job commit-memory
is **not** Linux address-space/RSS, and no Windows per-file hard quota is claimed:
`address_space_bytes` and `file_bytes` are null. The existing16MiB post-run output
check is not a hard disk quota. Windows CPU is Job user time, not CPU percentage.
No GPU or solver expansion. Python's Popen process handle is explicitly released;
Job/process/thread/snapshot handles are closed on setup/error/shutdown paths.

01's small `foundation/process_usage.py` records OS-measured peak RSS/working set
in KiB and user/system CPU in seconds. Job aggregate peak committed bytes and CPU
are separately labeled. Core model, solving, export and verification algorithms
and public1.0.0 contracts remain unchanged. `plan_job.py` only changes platform
usage collection and explicit UTF-8 reading; fixtures and geometry are preserved.

## Reproduce on Windows 10/11

Install Git, Python/uv as appropriate, then from the checked-out review branch:

```powershell
uv sync --locked --extra plan
uv run --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765
```

Open <http://127.0.0.1:8765/plan/> in Chrome. Submit the10×8 template, inspect three
backend SVGs/dimensions, download actual JSON/SVG/DXF/control reports, inspect the
backend sample version/Diff. Interactive editing/Undo stays DEFERRED and disabled.
Ctrl+C closes the session. Local temporary jobs are not durable project storage.
No Revit/AutoCAD/ETABS/SAFE control, EXE package or AI brain is included.
Architectural quality stays NEEDS_DESIGN_REVIEW; north/windows/daylight/furniture/
codes stay UNVERIFIED. Windows Server2022 CI is not a test on a user's10/11 laptop.

## Acceptance protocol

[Windows workflow](../.github/workflows/plan-windows.yml): path-filtered PR/manual,
readonly contents, windows-2022,10min, locked Python3.12/uv0.13.7/plan extra,
pinned playwright-core1.51.1 and installed real Chrome. Native probe/API/model test
commands and Chrome each run inside their own4GiB/120CPU-second Job with180s parent
wall timeout. Production children use their stricter45CPU/60wall bounds.

`tests/windows/probes.py` is explicitly selected on Windows (not disguised Linux
skips):9 real cases cover128MiB allocation failure,1s userCPU termination, timeout/
shutdown/root-exit descendant cleanup, denied setup before a marker can execute,
worker rejection without a parent Job, and repeated handle cleanup. Windows API
suite explicitly deselects3 POSIX-only rlimit probes and runs19 shared API cases;
38 model/geometry/DXF/history/negative cases run separately. All selected JUnit
cases must pass with zero skips. Fixture probes never allocate/spin in pytest.

The existing Chrome flow generates10×8 and verifies3 actual loaded SVGs,23 UI
clicked downloads, real displayed values/version-Diff and invalid/UNKNOWN/
INFEASIBLE empty-view behavior under existing Host/Origin/CSRF/path/CSP controls.
Independent artifact checking re-reads canonical models and four DXFs; screenshots,
actual downloads, JUnit, stdout/stderr, native probes and actual Job accounting go
into a7-day downloadable artifact. Evidence producers stop before manifest hashing.

Linux retains existing full planner workflow (all tests/Ruff/Schema, repeat/Undo/
negative outcomes and unchanged spatial-review pins), Studio browser workflow and
old DXF browser acceptance. Run links, actual counts and verified archive hashes
will be recorded after execution. Preliminary local Linux:597 passed/zero skips
44.78s; Ruff and two Schema catalogs/17models passed. Personal laptop:NOT_TESTED.

## Observed Windows issues during acceptance

Initial run43913433235 stopped at Schema because Git's Windows checkout converted
LF to CRLF. Targeted `.gitattributes` now preserves the byte-checked schema and
pinned Brief; neither public contract content nor catalog generation changed.
Run43913824701 executed native probes:7 passed; memory allocation was denied as
required but the OS-reported peak Job commit (275599360bytes) included the denied
256MiB attempt and exceeded the configured128MiB cap. The assertion incorrectly
treated that counter as accepted live commit. The probe now proves a32MiB allocation
succeeds and256MiB fails, queries the actual128MiB limit, and preserves the raw OS
peak without clamping. This is not a reason to weaken the production limit.

Run43914238211 confirmed32MiB success/256MiB denial and the actual128MiB limit;
a second overly strict probe assertion expected one OS process. Windows venv's
redirector launches its interpreter as a descendant (observed total2), so accounting
retains that real count and requires at least one process. This also demonstrates
why limits and cleanup cover the whole Job rather than only Popen's initial PID.

Run43915064641 retained actual worker stderr and located the positive-plan failure:
ezdxf's config lookup called `Path("~").expanduser()` after the deliberately minimal
child environment removed the Windows profile. Negative solves did not import the
DXF exporter, explaining their success. Windows children now receive an explicit
job-local XDG_CONFIG_HOME; no real user profile/config/API keys are inherited and
no exporter or solver logic is changed. The new shared API case proves confinement
failure is terminal with one attempt, no output and a clear error.

The next positive-run diagnostic exposed ezdxf's separate font-cache and `~` font
search as well. Its Windows environment now has a job-local USERPROFILE plus
XDG_CONFIG_HOME and XDG_CACHE_HOME. These are child-only locations beneath the
existing temporary Job; the parent's HOME/USERPROFILE are unchanged, real private
configuration/fonts are not read, and cache files are cleaned with the Job.

## Verified acceptance and review delivery

[PR #32](https://github.com/alirezamizbani/building-ai-studio/pull/32) remains based
on #31's branch, not main. Tested implementation head **69c1cb5613015c2ee79439ccc2a29e5b68096e81**.
Main fa6217a, #31 a7047b7 and #25 e2c3ba43 are unchanged and no PR was merged.

| Gate | Actual result/evidence |
|---|---|
| Windows Server2022,64-bit Python3.12.16 | [Run43917454698](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454698), all steps successful |
| Native Windows limits/cleanup | **9 passed**, no skips; real memory/CPU/tree/setup/handle probes |
| Windows API/security/resource tests | **19 passed**, no skips;3 explicitly deselected POSIX probes replaced by native suite |
| Windows model/geometry/DXF/history tests | **38 passed**, no skips; total selected Windows **66** |
| Chrome Windows157.0.8103.79 | Real10×8 form→Job→solver→model→verification→3 loaded SVG views,23 clicked downloads, zero JS errors |
| Independent download readback |3 canonical models plus edited model/four DXFs pass; displayed numeric values, access/areas, actual Diff and native UNKNOWN/INFEASIBLE verified |
| Linux full plan extra/regression | [Run43917454677](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454677), **598 passed in36.38s / zero skips**, Ruff/Schema, repeat/three options/edit/Diff/automatic Undo, native negatives and unchanged spatial review passed |
| Linux Studio/old DXF UI | [Studio43917454345](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454345):22 selected API tests included in598, Chrome/readback passed; [old DXF browser43917454245](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454245) passed |

[Download Windows report/screenshots/actual files](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454698/artifacts/14250072224),
775076bytes,7-day retention. Extract/open **index.html**. Six actual Chrome PNGs,
23 downloaded files, submitted Brief, Job/limits/accounting, native probes, API Job
stdout/stderr, all JUnit and reports are included. ZIP SHA256:
`3a911d4c1a5bb3e2de1391d75ba0be5e675f9fb3ce6a65da71d5ea2b255ab830`.
Downloaded and verified every **187** Manifest file hashes before re-running the
independent checker locally; all checks passed. Screenshot02-three-plans.png was
visually inspected. Each of the three canonical model JSON objects equals the
corresponding independently downloaded Linux model, not just an SVG comparison.

[Linux Studio artifact](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43917454345/artifacts/14252495477),
977638bytes; SHA256 `baf018149bb98e0d63bac8ca5aca3321a9fcdf2da84e4c011a893f4b0a573777`;
46 Manifest hashes and downloaded models/DXF independently rechecked.
[Small committed verification record](windows-evidence/ci-verification.json) retains
source heads, runs, counts, hashes, probes and unmodified OS resource measurements.

Production10×8 worker Job measured **122380288bytes peak Job commit**,1.453125user
CPU seconds +0.390625kernel CPU seconds,2 processes (venv redirector/interpreter),
zero active processes at completion; gateway elapsed about2.28s. Configured limits
remain4GiB commit/45s userCPU/60s parent wall. Chrome test Job measured358944768bytes
peak commit. Server counters in windows-resources.json are sampled before closing
its Job; the two live server processes at that sampling point are not a cleanup
failure. Native tree tests separately prove termination. Eight repeated launches
measured parent handle count167→168 (within the explicit+2 tolerance). Memory probe
preserves raw309202944byte peak including failed attempt rather than claiming it
stayed below128MiB;32MiB succeeded,256MiB failed with actual128MiB configured cap.
The1s CPU probe terminated with3.078125s OS-reported user CPU; Job CPU enforcement
has OS scheduling/accounting granularity, not real-time precision.

Executed commands include the two user startup commands, native/shared/model pytest
selections through the bounded Windows orchestrator, Ruff, Schema, full Linux pytest,
both real Chrome flows, independent downloaded artifact checks, protected-path
`git diff --exit-code`, `git diff --check` and141 local Markdown links checked.
No dependency/lock, public contract/catalog, model/history, solver, exporter,
verification algorithm, accepted Fixture, frontend or original gateway route changed.
The CLI orchestration file changes only OS usage collection and UTF-8 reads.

Remaining personal-laptop step: install64-bit uv/Python3.12 and Chrome as appropriate,
check out this dependent review branch, run the two commands above, repeat generation/
download/error/stop checks on the actual Windows10/11 laptop and record OS/version,
permissions/security software and resource behavior. That step is **NOT_TESTED**.
No EXE, application control, interactive Undo, multi-agent brain or paid service is
included. NEEDS_DESIGN_REVIEW and UNVERIFIED architectural inputs remain. Stop for
human review; no automatic merge or next implementation is authorized.

Final defensive review additionally makes handle closure/reaping unconditional
when an explicit termination API fails. A ninth Windows probe injects that error
and proves the actual KILL_ON_JOB_CLOSE mechanism still stops the full tree before
close returns/raises. The current pinned evidence above passes the new9-case suite (66 total),
including actual kill-on-close after the injected termination API error.

The final Windows browser run uses the requested exact URL
`http://127.0.0.1:8765/plan/` and exact gateway CLI port8765. The shared Linux
browser baseline remains on its existing isolated test port8766.
