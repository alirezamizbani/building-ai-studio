# Independent MFEB audit
Unofficial only. Run from repository root with the locked plan environment:
`uv run --extra plan python -m unittest discover -s tools/mfeb_audit -v`
`uv run --extra plan python tools/mfeb_audit/independent_eval.py model.json requirements.json`

Requirements must originate from the original problem, not the generated plan: site_boundary (Boundary polygon format), min_area_by_role (m²), min_door_width_m (m), windows_required, multifloor_required. Current evaluator checks room geometry, overlap, containment, minimum areas and declared access graph with opening proximity. It does not certify physical passage, exterior opening placement, wall obstruction, maximum areas, or physical clear width. Overall UNKNOWN is intentional until these gaps are closed. Do not use as official H25 evaluator.

## Observed evidence
On b1c0ced16890cf839b21919973816378f20071aa, seven hand-authored fixture tests passed: https://github.com/alirezamizbani/building-ai-studio/actions/runs/50481261944
Foundation and MVP failed at Ruff I001/C408, corrected in 8880111f58a8a29d84d03cbb3a86f597afdd6f1a. Subsequent CI must be checked separately.
H25 NOT_RUN; full runtime trace NOT_RUN; product quality NOT_VERIFIED.
