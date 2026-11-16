# SPIKE-HYWE-02 — architectural geometry assessment

**Decision: UNSUITABLE as a standalone architectural-plan engine at the pinned revision, under the required no-invented-area / preserved-contact constraints.**

SPIKE-01's connection PASS remains valid. It does **not** establish successful geometry. A strictly area-monotone repair of the actual HYWE Web footprint is **REJECTED** in both scenarios because Core adjacency includes point-only contacts. A different cell-support metric produces valid diagnostic polygons, but extends beyond the native footprint and is explicitly **not accepted as a native repair or an architectural plan**. No room size, wall, door, stair or engineering approval is inferred from a passing software test.

Owner: section 08, with sections 05/10 geometry/accounting checks. Branch `spike/hywe-plan-geometry` starts at PR #27 head `2954647acdb14a7468ef1c1a9c34f834c7b9d37b`; the new PR targets `spike/hywe-headless-bridge`, not main. Read the existing AGENTS, architecture boundaries, roadmap, SPIKE-01 code and raw evidence. GitHub confirmed #27 remains open, unmerged. Production `src/`, public contracts, root dependency lock and the ten-section architecture are unchanged. Upstream HYWE checkout remains clean.

## Execution and source provenance

Upstream: [vykrum/Hywe, e7f394c50c3e924cd7d879ab2f0121c45bc03dd0](https://github.com/vykrum/Hywe/tree/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0), MIT. .NET SDK 10.0.404.

The separate F# runner calls the real `Zaxel.generateMultiLevelLayout`, `Coxel.cxlPrm`, `Coxel.cxlAdj`, `Coxel.coxel` and `createBaseCoxel`. It also **executes the actual Web renderer geometry functions**: `svgCxlPrm → svgCleanPolygon → svgToCartesian`, matching `Panels/Layout.fs:125` before presentation scaling/padding. At build time, `evaluate.prepare_web` extracts the exact pure tail of upstream `Rendering/Graphics.fs`, beginning at `SvgCollinear`, into ignored `Runner/obj/WebGeometry.fs`. The wrapper adds only a module header and `open Hywe.Core`; no geometry code is translated or rewritten. Source SHA-256 is recorded in summary; MIT notice is copied into the ignored build directory. No browser, Bolero UI, WebGPU or vendored upstream source is needed.

Every acceptance scenario is freshly generated twice; native stdout is byte-identical, and diagnostic cell-model JSON is identical on repeated reconstruction. Existing SPIKE-01 cell coordinates, Core perimeters, boundaries, adjacency, ratios and elevations are checked against the committed #27 evidence and must remain unchanged. Separate implicit-boundary and count/Z probes are retained as native JSON/stdout/stderr.

## Root causes, with executable witnesses

### 1. Boundary escape is more than an SI conversion error

[`Xyxel.generateBaseCxl`, line 193](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Xyxel.fs#L193) makes occupied boundary cells by testing **integer centres** against the outer polygon/islands, only when net boundary area is positive. It never requires an entire cell envelope or generated room polygon to fit inside the domain. A centre at x=0 is allowed while the room envelope can reach x=-1 logical unit (−0.5 m at the experimental scale). Excluding courtyard centres similarly does not exclude polygon intrusion into that courtyard.

[`Coxel.cxlPrm`, line 349](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Coxel.fs#L349) collects neighbour/inside midpoints using **integer division**, discarding half-integer coordinates. It relies on [`Hexel.hxlOfs/cntSqn`, lines 278–299](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Hexel.fs#L278), a greedy neighbour walk, and flattens/deduplicates midpoint pairs. This is not an oriented boundary-edge polygonizer. [`Goxel.cleanPolygon`, line 217](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Goxel.fs#L217) removes sawtooth/collinear vertices and closes the ring; it does not guarantee a simple polygon, containment or non-overlap.

Executing Web's float-midpoint and hook/sawtooth routines changes the trace but does not restore those guarantees. Rectangle: **3 of 4 Core and 3 of 4 Web outlines self-intersect**. Courtyard/two levels: **4 of 7 Core and 2 of 7 Web outlines self-intersect**. Among the valid courtyard Web outlines, Living extends **4.8625 m²** outside the site, Studio occupies **1.333333… m²** of the courtyard, and two positive room overlaps are measured. Invalid outlines are not assigned a usable floor area; the report records validity and only their algebraic shoelace value.

### 2. `Size`, anchors and exclusive ownership are different quantities

[`Coxel.coxel`, line 48](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Coxel.fs#L48) stores the supplied `Count` as `Size`; it does not replace it with the final exclusive `Hxls.Length`. Its accumulator includes the initial seed; the returned `Base` is removed from a child's `Hxls`. The direct Count=1…4 probes confirm n child Hxls excluding the seed in an unconstrained case.

[`createBaseCoxel`, line 179](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Coxel.fs#L179) has a different root convention: it decrements Count, then puts Base back in Hxls while retaining the decremented Size. Direct probes show **root Size=n−1, root owned Hxls=n**. Thus root Size=11 versus 12 cells is a metadata/seed-convention discrepancy, not one missing square metre.

[`coxelChildren`, line 128](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Coxel.fs#L128) selects child anchors from the parent's available Hxls; those anchors remain owned by the parent. In both real scenarios, **every child Base is already in root Hxls**. Adding Base to child area double-counts ownership. Parent growth can also expand Hxls without updating Size. Core adjacency includes Base as well as Hxls; the observed graphs in these fixtures match the ownership graph, but this does not establish usable physical interfaces.

Greedy growth in `coxel`, [`incrementSet`, line 158](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Hexel.fs#L158) and `incrementsSet` drops exhausted increments and does not globally repartition rooms to fulfil weights. Rectangle Living stops at **27/28** owned cells with no reachable unassigned centre. Lower courtyard Service stops at **3/16**, although **13 legal centres remain unassigned elsewhere**; none are reachable from Service without crossing another room. This is a placement/constraint limitation, not repaired by relabelling Size.

With an upper E anchor, the `Some parentCxl` branch of `createBaseCoxel` copies the lower parent's Hxls, Name and Size, ignoring the requested upper root count/label. Upper root weight **32** therefore yields **12** cells and Size **11**, inherited from the lower root. This is separate from centre saturation.

### 3. Upper-level implicit boundary vanishes through a Z mismatch

[`Zaxel`, lines 77–109](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Zaxel.fs#L77) finds the previous level's parent and passes it to `prepareLayoutContext` with the **new** ordinal elevation. With W/H and no explicit O, [`Xyxel`, line 111](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Core/Xyxel.fs#L111) calls `cxlPrm parent newLevel`. Parent cells still have old Z; `cxlPrm` looks up neighbours with new Z in a set containing old Z. No matches exist: the perimeter is empty.

The runner proves `cxlPrm(parent,oldZ)` is nonempty, `cxlPrm(parent,newZ)` is empty, and projecting parent cells/base to newZ reproduces the old perimeter exactly. Meanwhile Zaxel's first pass calculated the ratio with no ParentCxl and rectangular W/H; second-pass generation gets an empty boundary. With only an island left, net area is non-positive and `generateBaseCxl` skips **both** outer and courtyard occupancy constraints. The real implicit-boundary probe contains upper cells outside the site and inside the courtyard.

Explicit inherited `O` bypasses this branch. Rebasing parent Z alone would bound the upper level to the **parent room trace**, not necessarily the intended full floor/site; an explicit per-level envelope policy is still needed. No upstream code is patched here.

## Logical grid versus CAD geometry

Core stores integer XY and an ordinal Z. VR neighbour offsets are `(±2,0)`, `(±1,±2)`; the lattice basis `(2,0),(1,2)` has determinant 4 logical area units. These are adjacency coordinates, not a CAD wall model. Z=1 maps to the returned elevation 3 m in these examples, not 0.5 m.

Web's [`svgCxlPrm`, line 162](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Web/Rendering/Graphics.fs#L162) preserves floating midpoints; its cleaning order/axis selection differs from Core. [`svgToCartesian`, line 242](https://github.com/vykrum/Hywe/blob/e7f394c50c3e924cd7d879ab2f0121c45bc03dd0/src/Hywe.Web/Rendering/Graphics.fs#L242) then shifts x by `0.5*(y % 2)` for VR (y for HR). This is a parity-dependent rendering transform, not a single linear metres conversion or a CAD topology contract. We execute it directly, including .NET remainder behavior. Presentation padding is omitted; all comparison SVG columns use a common Y-up view, which does not change topology or area.

The experimental 0.5 m/grid scale is inherited from #27 and is an explicit assumption. Node areas are integer relative weights, not guaranteed measured square metres. Comparison targets are deliberately normalized per level as `usable_site_area × weight / sum_weights`; they are targets, never output measurements. The audit's 5% allocation band is only an experimental comparison threshold, not an engineering acceptance standard. A direct one-cell probe measures **0.75 m²** for native Core/Web outlines at this scale; a Euclidean Voronoi cell of the same logical lattice measures **1 m²**. Therefore cell count, native rendered area and an alternative cell metric must not be silently interchanged.

## Two experimental paths, with different acceptance gates

**A. Strict native-footprint repair attempt (`native.py`): rejected.**

We interpret the actual upstream Web polygon using SVG's default **nonzero fill rule**. The outline's crossing linework is noded, polygonized into faces and classified by winding number. This recovers the drawn filled region, including self-crossing outlines, without a hull, buffer, gap fill or new room area. We intersect with site-minus-courtyard and remove overlaps by fixed ID priority (later rooms lose contested area). Every candidate is a subset of its native filled footprint; all area losses are recorded separately. Exported candidates are explicitly labelled `REJECTED` and `native_plan_accepted=false`.

Both candidates become valid, contained, non-overlapping polygons, but lose required positive-length contacts. More significantly, the following *source footprints already have only a point of intersection inside the permitted domain*:

| Scenario | Core-adjacent rooms | Native feasible intersection |
|---|---|---|
| Rectangle | Bedroom `L0.1.2` / Service `L0.1.3` | Point **(5,7) m**, shared length 0 |
| Courtyard, lower level | Studio `L0.1.2` / Service `L0.1.3` | Point **(2,7) m**, shared length 0 |
| Courtyard, upper level | RoomA `L1.1.1` / RoomB `L1.1.2` | Point **(6.5,2.5) m**, shared length 0 |

This is not just a poor overlap-priority choice. If repaired room polygons A′⊆A and B′⊆B remain in the permitted domain, A′∩B′⊆A∩B∩domain. An intersection that is only a point cannot acquire a positive-length interface by deletion. Inventing a corridor or reallocating new space would violate this repair's constraints. Point contact cannot serve as a usable room interface or doorway. The witnesses are serialized as real Point geometries, not inferred coordinates.

**B. Alternative owned-cell support model (`geometry.py`): diagnostic only.**

We derive the Euclidean Voronoi support for each actual exclusive Hxl, with VR vertices `(−1,−0.75),(0,−1.25),(1,−0.75),(1,0.75),(0,1.25),(−1,0.75)` in logical units. HR rotates the stencil (unit-tested; full HR layouts are not evaluated). The support is an explicit *new interpretation* of the lattice, not a HYWE output polygon. Only actual Hxls are used; borrowed Base anchors and unassigned cells are never filled. Union and domain intersection produce valid polygons and preserve all six rectangle and eight multi-level Core contacts. An independent half-plane implementation, shoelace area calculation, overlap and containment auditor verify this model.

However, these polygons contain regions outside the original native SVG fill: e.g. **1.075 m²** outside the native root footprint. `metric_comparison` records this for every room. They are **not accepted as area-preserving native repair**. The cell model is retained to show what a complementary geometry engine could derive only after adopting and reviewing a different geometric contract. Geometry accounting within this alternative metric must not be mistaken for conservation of native rendered area.

## Before/after evidence

| Scenario | Before: Core / Web invalid outlines | Strict native attempt: valid non-overlap occupancy | Strict contact result | Diagnostic cell model only |
|---|---|---|---|---|
| 10×8 m rectangle, 4 spaces | 3/4 / 3/4 | 72.227083… m² total inside 80 m² site | **REJECTED**, one lost contact | 72.25 m²; 7.75 m² unassigned; all 6 contacts preserved |
| Central 2×2 m courtyard, lower 4 spaces | Combined two levels: 4/7 / 2/7 | 55.804166… m² inside 76 m² net domain | **REJECTED**, one lost lower contact | 56 m²; 20 m² unassigned |
| Same courtyard, upper 3 spaces | Included above | 49.491666… m² inside 76 m² net domain | **REJECTED**, one lost upper contact | 49 m²; 27 m² unassigned; all 8 combined contacts preserved |

For the alternative metric, lower Service is **2.5 m² vs normalized target 16 m²** (−84.375%); upper root is **12 vs 32 m²** (−62.5%). Even this more regular model cannot solve allocation by clipping. The strict native candidate similarly under-allocates and fails contact preservation. Unassigned areas are left unassigned and visible, not silently distributed or counted as rooms.

- [Rectangle four-column comparison SVG](evidence/rectangle.comparison.svg)
- [Courtyard / two-level comparison SVG](evidence/courtyard_multilevel.comparison.svg)
- Actual native JSON and Web coordinates: `*.raw.json`.
- **Rejected** strict native candidates and their source fill polygons: `*.native-repair.geometry.json`.
- **Diagnostic alternative** polygons: `*.geometry.json`, with `native_repair_accepted=false`.
- Per-room validity, exact area/accounting, contacts, target deviations and point witnesses: `*.comparison.json`.
- Native stdout/stderr, commands, hashes, build results, implicit-boundary probe: [evidence/](evidence/); CI publishes fresh artifacts.

All exported planar geometries have explicit metric coordinates, level index and elevation. They are experimental GeoJSON-style records, not changes to Building AI Studio public schemas or an IFC/DXF claim. No fake coordinates substitute for HYWE results. Synthetic adversarial test controls are confined to the test file and never exported as scenario results.

## Independent tests and reproduction

Isolated `spikes/hywe_geometry/pyproject.toml` + `uv.lock` pin Shapely 2.1.2 (GEOS) and pytest 9.2.0 with transitive package hashes. Root `pyproject.toml` / `uv.lock` and `src/` are unchanged. The geometry engine is a CPU-only local library, not an external service.

```bash
uv sync --locked
uv sync --project spikes/hywe_geometry --locked
# Clean pinned upstream checkout from SPIKE-01, or clone/check out the pinned revision.
DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_PROCESSOR_COUNT=2 DOTNET_GCHeapHardLimit=0x40000000 \
  uv run --project spikes/hywe_geometry --locked python -m spikes.hywe_geometry.evaluate \
  --upstream /path/to/Hywe --dotnet dotnet
HYWE_GEOMETRY_EVIDENCE=spikes/hywe_geometry/runs \
  uv run --project spikes/hywe_geometry --locked python -m pytest spikes/hywe_geometry/checks_geometry.py -q
uv run pytest -q
uv run ruff check .
uv run python -m building_ai.contracts.schema_export --check
```

The isolated tests are explicitly selected as `checks_geometry.py`; root Foundation CI keeps running its existing 544-test suite without acquiring Shapely. Geometry tests cover whole-polygon site/courtyard containment, overlap, independent half-plane cell support and shoelace measurements, no invented native area, count/anchor provenance, allocation failures, connectedness, positive-length Core contacts, Z/count probes, native Web differences, repeatability, XML-valid SVG and deliberate corruption. A synthetic cut that would sever a contact is rejected. A native repair losing contacts is also rejected. **Passing these tests confirms the assessment and its rejection gates, not acceptance of a plan.**

Local verification: **40 geometry checks passed**, **544 existing tests passed in 23.53s**, Ruff passed, two Schema catalogs for 17 models verified. Native runner build: zero warnings/errors. The dedicated GitHub Actions workflow regenerates real Core/Web evidence and tests those fresh files (not only committed snapshots), then uploads JSON, SVG, stdout/stderr and JUnit XML. Limits: ubuntu-24.04 standard runner, 8-minute job, 360s evaluation, 120s per subprocess/CPU limit, 90s geometry-test timeout, 2 .NET logical processors and 1 GiB managed heap per .NET process; artifact retention seven days. No paid runner size or Codespace is requested. Resource JSON measures child high-water RSS and waited subprocess CPU, excludes setup and persistent build-server work, and is not a billing estimate.

## Decision and required complement

The pinned HYWE API is an integer-grid spatial growth and visualization engine. It does not provide a validated polygonal subdivision, area-constrained allocation, wall/opening topology or verified multi-level circulation. Count metadata, Z-boundary mismatch and inherited upper root count are implementation defects/conventions that can be addressed upstream. Greedy allocation without global constraints, point-only contacts in native visual geometry and missing architectural semantics require a broader geometric/planning contract; correcting one arithmetic operation does not supply it.

**UNSUITABLE for direct standalone architectural-plan production under the tested constraints.** Keep HYWE, if desired, only as a conceptual adjacency/weight seed. A complement is required: a reviewed polygon/topology engine (the GEOS experiment proves local geometry operations), plus a deterministic area/adjacency/width-aware partition or optimization engine, and wall/door/stair/vertical-circulation generation with independent acceptance tests. This complement must explicitly allocate real regions and validate measured areas; it must not silently reinterpret native drawn area or declare a clipped rendering to be a compliant plan. No such production engine or new public contract is introduced here.

No AI API, GPU, Codespaces, Revit or main-core modification was used. Network use is limited to GitHub and SDK/package installation. No PR is automatically merged.

Final local measured evaluation: **7.946s** wall, **6.782s** child user CPU + **1.856s** system CPU, **251,928 KiB** maximum child RSS. See `evidence/resources.json`; setup, regression tests and persistent build-server accounting are excluded.

## GitHub reproduction and review

[PR #28](https://github.com/alirezamizbani/building-ai-studio/pull/28) targets **`spike/hywe-headless-bridge`**, dependent on #27 at `2954647`, and is open/unmerged. Implementation commit: `42b6ce8db31d8aaaf7538b61ba11cda6de48a19e`.

- [Geometry Actions run 43843481296](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296): **success**, **40 passed in 0.45s** on fresh Core/Web output. Assessment remains **UNSUITABLE**, native repair **REJECTED**; test success does not override either.
- [Foundation run 43843481284](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481284): **544 passed in 21.18s**, Ruff successful, 2 Schema catalogs / 17 models verified.
- [Artifact: 45 evidence files](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296/artifacts/14214610841), 42,163-byte zip, retention until 2026-11-23. Download verified against SHA-256 `6edc8745b5d8f4b16d388aff890dc5ac324f1233cae10928e9d6ead24f474e98`.
- Native stdout, diagnostic geometry JSON, rejected native repair JSON and comparison SVG are **byte-identical between local and Actions** for both scenarios. Verification, CI summary and resources are committed in `evidence/ci-*.json`.
- CI evaluation: **17.559s** wall, child user **2.032s** + system **0.341s**, maximum child RSS **145,652 KiB** (~142 MiB). Both full PR workflows took approximately **38s** each, including setup/tests/upload; elapsed time is not a billing estimate.

Changed files are contained in `spikes/hywe_geometry/` (separate runner, native repair attempt, diagnostic model, independent auditor/tests, report and JSON/SVG/log evidence, isolated pyproject/uv.lock), `.github/workflows/hywe-geometry-spike.yml`, root `.gitignore`, and the additive SPIKE-HYWE-02 roadmap entry. The inherited SPIKE-01 files and production core are unchanged.
