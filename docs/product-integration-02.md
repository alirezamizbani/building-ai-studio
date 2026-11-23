# PRODUCT-INTEGRATION-02

Local integration branch integration/product-integration-02, base main d3dec605.
Combines PR36 head91e76e29 and PR38 heade3970e51 without changing either remote branch.
Resolved frontend/plan.html, frontend/plan.js and gateway/dxf_web_app.py by retaining both site and CAD flows, security checks, downloads and lifecycle handling.
One bounded adapter correction: existing COM retry now also covers property reads (document identity, entity geometry, units/version and Documents collection). No solver, public contract or CAD algorithm rewrite.

Actual Windows acceptance: translated-mm.dxf uploaded through Studio8766, original10x8m boundary confirmed with source translation12000,-3000 and mm-to-m scale0.001; staged residential/one-floor/one-unit/two-bedroom Brief, entry5.5m, bedroomA min/target14. Solver accepted option1 with bedroom14.08m2.
Product button built a real AutoCAD2026 DWG, closed/reopened and independently verified it:21 entities,15 XData IDs, coordinate delta0m, tolerance1e-8m and1e-8m2. Geometry and DXF PASS.
Output relative to mission root: outputs/PRODUCT-INTEGRATION-02/jobs/a06f32ce865a472d9fbaa440d62ad240/plan.dwg and verification.json/readback.json/readback.dxf/model.json/brief.json.
Source binding evidence, run and Brief retained in outputs/PRODUCT-INTEGRATION-02. Prior CAD01/CAD03/CAD04 hashes unchanged.
Earlier COM rejections retained as FAIL jobs; only final verified output is PASS. Existing native property reads lacked the bounded retry already used for methods; extending the same mechanism enabled actual readback.

94 targeted site/CAD/planner tests passed before the property correction; final rerun logged externally. Ruff and Schema catalogs passed. No full suite or new CI run claimed.
Only local integration, not a main merge or acceptance of original PRs. Codex-closed test remains NOT_TESTED. Irregular plots/AI/professional architecture quality unchanged and outside scope.
Ready for review of combined changes; remote CI and owner approval remain required before final merge.
