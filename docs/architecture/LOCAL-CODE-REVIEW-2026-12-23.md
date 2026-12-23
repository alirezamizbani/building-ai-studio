# LOCAL-CODE-REVIEW-2026-12-23 — review candidate, not release

Base: user-supplied `building-ai-studio-main.zip`; no Git metadata. No GitHub mutation, merge, or external deployment performed. Owners: 02 Gateway, 03 Studio, 04 Drawing Intelligence, 10 Verification. No change to master architecture, dependency lock, or public foundational schemas.

## Corrected

- 02: bounded local opt-in diagnostic log (rotating 1 MiB + two backups) with Job ID, exception traceback and at most 64 KiB of failed worker stderr. Diagnostic failures cannot mask the terminal failure transition; logs never included in HTTP result. No input/Brief/stdout copy. Review stderr before sharing. 13 exact JSON POST routes use an explicit dispatch allowlist, preserving access checks, status codes, and binary routes.
- 03: unit selection invalidates old site confirmation and results until calibration is applied. Existing overlay is guarded by source hash, layer, origin, scale and dimensions. Grid contrast and screen-space density indication improved. Interior rectangle-only solver scope explicitly disclosed.
- 04: planar DXF dimensions measured from WCS definition points, with aligned length distinct from rotated projection; unsupported nonplanar geometry refused. Observed old aligned 3 rather than 5 on local ezdxf 1.4.4.
- 10: independent rejection of overlapping wall material (including duplicates with distinct IDs) and incorrect entrance centre.

## Remaining structural work, in order

1. Data-driven room roles and adjacency/access graph. Extend versioned Brief and model by explicit migration, not by weakening the fixed-six-role validator; retain legacy fixtures. Derive topology search, solver variables, export labels and independent checks from that shared model. Acceptance: one/two/three bedrooms and variable room counts, infeasible cases, no disconnected spaces.
2. Polygon-native engine: formulate setbacks/envelope, free-space and obstacle checks against actual closed geometry, not an inscribed rectangle. Independent containment/overlap, access and edge validation; include concave/rotated/multi-edge sites. Never label rectangular output as whole-polygon design.
3. Split plan service by job lifecycle, edits and studies behind existing public interfaces; split JS into modules only with passing browser tests. Introduce incremental typing and JS lint with reproducible dependencies and avoid sweeping changes unrelated to runtime quality.
4. Extend quality evaluation for daylight/windows, circulation, privacy, furniture, buildability and jurisdiction-specific rules. Then connect ML/model proposals and shared Coordinator through verified interfaces. Real Revit/AutoCAD/ETABS/SAFE control requires licensed execution and readback evidence.
5. Maintain single roadmap and compact evidence index; move bulky generated CI evidence only with traceability retained. Confirm copyright and desired license with owner before adding LICENSE. Public repo visibility alone is not an open-source license.

## Environment limitations

Python 3.13.5 available, project pins 3.12. Download blocked by DNS. Installed pydantic 2.13.5 (lock 2.14.3), ezdxf 1.4.4 (lock 1.4.5), shapely 2.1.2; OR-Tools absent. Ruff unavailable. Schema check reports both catalogs outdated in this non-pinned environment; root cause not independently proven; no schema regeneration attempted. JavaScript syntax checked with Node; actual browser launch not verified. Windows, DWG live roundtrip and official H25 benchmark not rerun. No claim of professional design quality or regulatory approval.

## Executed evidence

- Full available pytest suite after all code changes: **573 passed, 118 skipped, 39 warnings** (71.72 s), exit 0. No failing executed test. Skipped tests are not acceptance evidence; many require the missing OR-Tools extra or platform-specific environment.
- Focused gateway/geometry/DXF tests after diagnostics/routes change: **26 passed** (16.23 s).
- `node --check frontend/plan.js` and `python -m compileall -q gateway src`: exit 0.
- `python -m building_ai.contracts.schema_export --check`: both catalogs reported outdated in the non-pinned environment. NOT PASS.
- `uv sync --locked --extra plan`: blocked by unavailable network/DNS while obtaining Python 3.12. Ruff and end-to-end browser acceptance not completed.
