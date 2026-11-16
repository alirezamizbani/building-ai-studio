# SPIKE-HYWE-01 — headless bridge

**PASS for the experimental Python ↔ HYWE connection; geometry acceptance LIMITED.**
Owner: section 08 (generation experiment), with section 05/10 validation evidence.
No production module, public contract, dependency lock or existing mission ID changes.
This spike does not complete P08-1, P05-1 or P10-1.

## Verified preflight (2026-11-16 UTC)

- GitHub `main`: `3416e184ae78a61c2fd5cc4a89161998b9dd6943`, unchanged from the supplied baseline.
- Latest main Foundation CI: [43412346044](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43412346044), success. Job `131841604923` logs confirm **538 passed in 18.45s**, Ruff success, 2 Schema catalogs / 17 models.
- PR [12](https://github.com/alirezamizbani/building-ai-studio/pull/12): OPEN, conflicting governance proposal. PR [25](https://github.com/alirezamizbani/building-ai-studio/pull/25): OPEN, local assistant MVP. PR [26](https://github.com/alirezamizbani/building-ai-studio/pull/26): OPEN / DRAFT, roadmap proposal. None merged or modified by this mission.
- Read `AGENTS.md`, `docs/MASTER_ROADMAP.md` and `docs/architecture-boundaries.md` on main. Roadmap introduction still described 400 tests and 04.8 as in review; the new spike ledger records the verified baseline without adopting PR 26 wholesale.

## Upstream and real API

Pinned MIT-licensed upstream: [vykrum/Hywe at e7f394c](https://github.com/vykrum/Hywe/tree/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0).
Downloaded separately; no upstream source is copied into the application.
.NET SDK **10.0.404**; both `Hywe.Core.fsproj` and `Hywe.Tree.fsproj` build on Linux without a browser or WebGPU, with zero errors/warnings.

- `Hywe.Core` is F# targeting `net10.0`, no explicit third-party PackageReference. Its ordered sources are Hexel, Coxel, Goxel, Lexel, Xyxel, Nexel, Zaxel. SDK restore includes FSharp.Core.
- `Hywe.Tree` also targets net10.0, references Core and Elmish 4.1.0. It manages tree editing, serialization and visualization, rather than being a headless CLI. `TreeNode` includes UI XY, GUID identity, string weights, children, level and extrusion. The bridge does not depend on Tree or its randomly generated editor GUIDs.
- No standalone Core CLI is present. `Runner/` is a small F# console adapter using public APIs; it has no layout implementation.
- `Lexel.processFullString` parses `L#` levels / `N#` nests. Attributes include `Q` sequence, `L` elevation, `W/H`, `O` outer boundary, `I` islands, `E` entry, `X` unbounded flag/scale and `T` thickness. Nodes use `(id/integer-area/label[/extrusion][/B=base])`, with dot-separated parentage. Malformed nodes can be silently dropped by Lexel, so the probe asserts exact expected node counts.
- `Xyxel.prepareLayoutContext`, `generateBaseCxl`, `generateCxlLayout` compute a single level, occupancy, integer area reproportioning and boundaries. Area ratio defaults to boundary area / (sum of weights × 4); counts are rounded, with a minimum of one for positive weights. Actual occupancy can fall short.
- `Zaxel.generateMultiLevelLayout syntax "0" [||] None None None` resolves multi-level generation and optional nesting. It returns **Cxl[], boundary arrays, elevation array, ratio array**. In this path node extrusion is parsed but not forwarded into the raw layout tree; it is not evidence of per-room solids.
- Each Cxl has `Name`, `Rfid`, `Size`, `Seqn`, `Base`, `Hxls`. The runner exports actual `hxlCrd` cell coordinates, `cxlPrm |> cleanPolygon` traces and `cxlAdj` matrices per level. `Size` is the post-generation reported count, not necessarily the original requested count. Arrays and string IDs avoid direct serialization of F# union values.

## Units and geometry interpretation

HYWE Core uses **integer logical XY**, not SI. Neighbour offsets depend on sequence (e.g. VR `(2,0)`, `(1,2)`), and cell `z` is an ordinal level index. `L` supplies physical level values separately; the returned elevations include the last level plus `T`. For this experiment only, XY uses **0.5 m per logical integer**, with Decimal conversion and rejection of off-grid input. Thus 10 × 8 m becomes 20 × 16 grid coordinates, and z=1 maps to elevations[1]=3 m, not 0.5 m.

Area inputs are integer relative weights (rectangle 12/28/20/20; courtyard lower 12/28/20/16, upper 32/24/20). They are not a guarantee of square metres, actual floor area or room compliance. The grid's factor-of-four count convention must not be substituted for measured polygon area.

SI export is explicitly the scaled **logical plane**, preserving every upstream point. HYWE Web's renderer separately applies a half-unit parity adjustment in `Graphics.fs:toCartesian`; the bridge does not copy renderer transforms or claim visual parity, regular hexagon geometry or CAD validity. `cxlPrm` uses integer midpoint arithmetic and `cleanPolygon` can retain irregular traces. Both native grid and SI coordinates remain available for independent review.

## Reproduce

Requires git, Python 3.12, .NET 10.0.404 and package-download access for setup only:

```bash
git clone https://github.com/vykrum/Hywe.git .hywe-upstream
git -C .hywe-upstream checkout e7f394c50c3e924cd7d879ab2f0121c45bc03dd0
DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_PROCESSOR_COUNT=2 DOTNET_GCHeapHardLimit=0x40000000 \
  python spikes/hywe/bridge.py --upstream "$PWD/.hywe-upstream"
uv sync --locked
uv run python -m building_ai.contracts.schema_export --check
uv run ruff check .
uv run pytest -q
python -m unittest discover -s spikes/hywe -p test_bridge.py
```

`bridge.py` verifies a clean pinned checkout, builds Core, Tree and Runner independently with `-c Release -m:2`, then invokes `dotnet Runner.dll` using JSON stdin/stdout, twice for each acceptance scenario. Each subprocess has a 120s timeout. Input, raw JSON, validated SI JSON, command, return code, elapsed time, stdout and stderr are retained. A negative implicit-boundary probe is also saved. Any build, protocol, determinism or strict validation failure exits nonzero; no replacement coordinates or fallback layout exists.

## Observed results

| Scenario | Real output | Validation / limitation |
|---|---|---|
| 10 × 8 m rectangle, Lobby/Living/Bedroom/Service | 4 Coxels, **79 cells**, one adjacency matrix; elevations [0,3] | All centres inside site; closed extractable traces. Seven trace vertices leave the site, down to -1 grid = -0.5 m. Reported and actual counts differ for two nodes. |
| Central 2 × 2 m empty courtyard, two levels | 7 Coxels, **118 cells**, two adjacency matrices; elevations [0,3,6] | All centres inside site and outside courtyard with explicit O. Root base XY is identical on both levels, matching E=1; this is entry anchoring evidence only. Ten trace vertices leave the site. Lower Service has only 3 actual cells against reported Size=16. |

Both acceptance scenario stdout payloads were **byte-identical across two runs**, including order. SHA-256 values are recorded in `*.validated.json`. Validation independently checks the pinned engine, node identity/count, integer cells, no overlaps per level, bounds, courtyard exclusion, returned boundaries, trace closure, adjacency dimensions/symmetry/diagonal, elevations and Decimal round trips. Six rejection/conversion tests cover corrupted boundaries, overlapping/outside cells and non-representable SI inputs.

**Negative probe:** W/H without an explicit outer `O` can lose the upper outer boundary when E references the previous root. `implicit-boundary-probe.raw.json` contains an upper boundary list consisting only of the island; upper cells then occupy the courtyard and extend outside the site. Explicit `O` avoids this centre-occupancy failure, but does not fix perimeter overhangs or under-allocation. Nothing is clipped or repaired in the runner.

`entry_anchor_evidence` is an adapter comparison of returned base coordinates and parsed E, clearly labelled as derived. Core supplies horizontal adjacency; no usable stair/door/opening, traversability, cross-level circulation edge, mesh or IFC is proven. A courtyard free of cell centres does not establish that every perimeter edge respects that void.

## Evidence, resources and next decision

[Committed local evidence](evidence/) preserves raw outputs, validation, build stdout/stderr and resource data; CI produces fresh evidence in a seven-day Actions artifact. `.github/workflows/hywe-spike.yml` uses ubuntu-24.04, an 8-minute job ceiling, 360s bridge ceiling, 120s per subprocess/CPU ceiling, two .NET logical processors, build concurrency 2 and a 1 GiB managed heap cap per process. These are execution limits, not a claim to cap aggregate machine RSS or runner billing. Existing Foundation CI still checks all Python tests, Ruff and schemas independently.

Local SDK download was 243,138,887 bytes; resource JSON measures the subsequent build/run, excluding download/install, Python dependency setup and regression tests. Initial sandbox execution could not create the NuGet mutex, and existing web tests could not open loopback sockets; rerunning with execution permission succeeded. No code was altered to bypass tests.

**Recommendation:** retain HYWE as an isolated, pinned section-08 prototype. Before a production adapter, independently validate/repair planar topology and containment, resolve allocation shortfalls and upstream implicit-boundary behavior, specify a reviewed SI/renderer mapping, and establish real vertical-circulation semantics. Do not change public contracts or promote this result to engineering approval. No language-model API, project secret, Codespace, GPU or Revit was used. Network activity was limited to GitHub and SDK/package setup.

Final local verification: **544 passed in 22.37s** (538 existing + 6 spike checks), Ruff passed, Schema export verified 2 catalogs / 17 models. Final measured build/run: **7.634 s** wall, **6.425 s** child user CPU + **1.373 s** system CPU, **194,480 KiB** child maximum RSS (about 190 MiB). Host reported 3 CPUs; .NET was restricted to 2 logical processors. Setup and CI billable duration are outside this local measurement.

## GitHub review and independently reproduced CI

[PR #27](https://github.com/alirezamizbani/building-ai-studio/pull/27) is open for review, not merged. On implementation commit `a1bcb514a48e7e11ba37c365e9d872771135b8b7`:

- [HYWE run 43837940108](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108): **success**, full workflow approximately 41s including setup/upload. [Download 36 evidence files](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940108/artifacts/14211891694), 21,601-byte zip, retained until 2026-11-23.
- [Foundation run 43837940141](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43837940141): **544 passed in 19.14s**, Ruff and Schema checks successful; workflow approximately 31s.
- Downloaded artifact verified: both scenario stdout SHA-256 values **match the local run**, in addition to each environment's repeated-input determinism. CI build/run measurement: **25.513s**, child user **2.754s**, system **0.622s**, maximum child RSS **146,040 KiB** (~143 MiB), host 2 CPUs. See `evidence/ci-resources.json`, `ci-summary.json` and `ci-verification.json`. Child usage excludes work not accounted to waited subprocesses, including persistent build servers; it is not aggregate workflow CPU or memory.
- Push-triggered Foundation and HYWE runs also succeeded (37s and 35s respectively). These durations describe observed elapsed workflow time, not billable minutes or a monetary cost. No paid runner size was requested.

Changed paths: `Runner/Program.fs`, `Runner/Runner.fsproj`, `bridge.py`, `test_bridge.py`, this report and `evidence/*`, plus `.github/workflows/hywe-spike.yml`, root `.gitignore` and `docs/MASTER_ROADMAP.md`.
