# ResPlan reference search — experimental

Upstream: https://github.com/m-agour/ResPlan (data CC BY 4.0; code MIT).
Attribution: ResPlan dataset authors (see upstream repository and LICENSE).
Pinned source revision e2b78fe069aee1ab1e1828a612743f308e3c32a7.
The derived index contains room area and proximity summaries, not copied plans.
The released pickle is executable serialization: only run the installer if you
trust the pinned upstream release. Its Git blob and size are checked before
unpickling. Runtime never unpickles and never downloads anything.

From the repo root, after installing the existing plan extra:
```
uv run --locked --extra plan python -m building_ai.design.resplan_reference --trust-pinned-upstream-pickle
```

Then launch Studio normally and choose ResPlan in the simple generation mode
selector after binding an uploaded site, or in advanced search settings.
The approximately 100 MB archive is fetched once; the compact local index is
not committed. A missing or malformed index blocks this mode instead of
silently reverting to the baseline. Keep the index unchanged for publication
and archive replay; a changed index invalidates previous reference evidence.

The existing CP-SAT solver still fits rectangular bands to the brief; retrieval
uses similar dimensions and room areas and influences actual family ranking
using measured room proximity (not door access). The worker and publication
gate recompute the same strategy. Independent geometry and DXF checks remain
mandatory. Scope: one rectangular storey, two bedrooms, existing fixed room
profile. The integrated POLYGON_RESPLAN_SEARCH mode uses the same retrieval
prior plus the witnessed full-parcel footprint solver, a variable rectangular
building footprint, south access, and independent containment. The rooms are
still orthogonal, not a polygon-native generator. The upstream dataset is
South Asian, not Iranian building-code data.
No claim of professional quality, neural generation or arbitrary floor plans.

FLOORA: Apache-2.0, structured multifamily DSL and pretrained weights; needs a
new geometry adapter and isolated runtime. Graph2Plan: legacy Python/PyTorch,
MATLAB postprocessing and separate RPLAN data rights; not integrated here.
HouseDiffusion: upstream explicitly prohibits commercial use of code and
weights; not integrated. No model is marked active until real inference and
canonical geometry/CAD publication are demonstrated.

Tests use synthetic polygons for deterministic adapter and publication tests;
these do not certify the upstream data download or model inference.

After installing the trusted pinned data, run `uv run --locked --extra plan python -m tools.resplan_acceptance` from the repository root. This checks an actual worker submission and download, requires at least one accepted data-ranked graph (not merely the vertical baseline), and saves evidence in `resplan-evidence/`. It does not certify Iranian building regulations or arbitrary boundaries.
