# MVP-PLAN-01 downloadable product

Extract this artifact and open **`product/index.html`** locally. No server or network is required.

- `product/option-1/`, `option-2/`, `option-3/`: accepted concept plans, each with SVG, true-size DXF in metres, canonical building-model JSON, area/access report, geometry checks and DXF readback checks.
- `product/comparison.json`: spatial differences after ignoring mirrored copies and interchangeable bedroom labels.
- `product/version-2/`: real geometry edit raising Bedroom A's minimum/target area to 14 m².
- `product/changeset.json` / `diff.json`: parent/new snapshots and complete changed-field list.
- `product/undo-restored/` / `undo.json`: restored original model and regenerated files; model digest must equal the original.
- `product/brief.json` / `edited-brief.json`: exact experimental inputs and assumptions.
- `product/run.json`: independent statuses for minimum MVP acceptance, three options and Undo. `MVP_PASS` is the minimum (at least one independently accepted model with readable JSON/SVG and valid DXF), distinct from three-option/Undo flags; final acceptance additionally requires the actual Actions and file-readback evidence.
- `product/manifest.json`: relative paths, sizes and SHA-256 hashes. DXF metadata may differ between writes; geometric readback, model JSON and SVG are tested for reproducibility.
- `infeasible/`: deliberately impossible 100 m² living-room request within the 80 m² envelope. No model/SVG/DXF plan is generated.
- `unknown/`: native CP-SAT budget-exhaustion fixture; explicit UNKNOWN, not INFEASIBLE, with no model/SVG/DXF.
- `repeat/`: a second real run; all model/SVG bytes must match the first, with independent DXF readback.
- `acceptance.json`: strict disk-readback result, actual test count, zero skips, distinct layouts, real change/Undo, hashes, HTML links and both negative cases.
- `engine-comparison/`: isolated third-party capability benchmarks. Its native example drawings are **not** the accepted MVP product and do not share the same brief.
- `logs/`: actual command output, regressions and JUnit report.

The product validates the explicit geometric brief. It does **not** assert regulatory compliance, licensed architectural quality, daylight, door swings, furniture clearance, structural safety, services or BIM readiness. Openings are clear passages with the dimensions stated in the Brief; no unknown building rules are assumed.

Third-party comparison source/license references: FloorPlan6 AGPL-3.0 at https://github.com/poolpet/floorplan6/tree/0f8a1421171f9576db74e5e2dd83a945bbbec412 ; Architectural Concept Design MIT at https://github.com/Mhrnqaruni/ai-agent-skill-architectural-concept-design/tree/93c3d79e296c1674136edfdf85ca67751c08e797 (its PDF/PNG path uses AGPL/commercial PyMuPDF). These are isolated capability examples, not product dependencies or accepted MVP options.
