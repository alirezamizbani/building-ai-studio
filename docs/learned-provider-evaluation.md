# MFEB-LEARNED-CAD-01: evidence and reuse-first experiments

The user rejects another manually programmed catalogue of rectangular room families. The mission reuses learned generators and limits project code to data adapters, coordinate conversion, independent checking, CAD drafting, selection and repair. Keep MFEB V3.2 and H25 unchanged. The primary evidence must be a live run starting with an uploaded parcel and ending in a verified editable DXF, not model names in a registry.

## Research findings and decision

| Candidate | Verified input/output and evidence | Decision / blockers |
|---|---|---|
| [Text2Floorplan](https://github.com/Poierion/Text2Floorplan/tree/7c78ace2e587ac246a780abc144defb147b838ed) | Flow Matching, fixed text prompt grammar, local CPU supported by upstream; 193 MB published inference checkpoint; native JSON rooms, walls, openings and railings. MIT original code, separate terms for model/data. | Selected local research experiment. Not conditioned on parcel and not furnished. Rigid placement rather than distortion or cropping. Recheck weight/data rights before commercial deployment. |
| [Graph2Plan](https://github.com/HanHan55/Graph2Plan) | Building boundary and layout graph conditioned generation; older environment, MATLAB postprocessing in upstream; license not established. | Candidate for whole-footprint conditioning, do not claim installed or active; qualify weights/rights and vector output first. |
| [HouseDiffusion](https://github.com/aminshabani/house_diffusion) | Graph-conditioned vector layouts. Not a complete parcel-to-technical-drawing/furniture pipeline. | Keep as comparison, qualify compatible runtime, weights, constraints and license before connection. |
| [FLOORA](https://github.com/AutodeskAILab/floora) | Learned floor assembly of units, corridors and cores, rather than furnished individual rooms. | Investigate for hierarchical multi-unit assembly later; no laptop proof. |
| [ATISS](https://github.com/nv-tlabs/ATISS) / [paper](https://nv-tlabs.github.io/ATISS/) | Room mask/type conditioned autoregressive 3D bounding boxes. Source license restricts usage to noncommercial research/evaluation with NVIDIA processors. Standard workflow depends on compiled fast-transformers and preprocessed 3D-FRONT/3D-FUTURE assets. | Not a suitable default CPU provider on this laptop; no code or weights copied here. |
| [SemLayoutDiff](https://github.com/3dlg-hcvc/SemLayoutDiff) / [paper](https://3dlg-hcvc.github.io/SemLayoutDiff/) | Pretrained SLDN (architecture-conditioned semantic map) + APM (positions, orientations, scales, categories); official inference uses doors/windows and bedrooms/living/dining rooms. Published weight links, but root license and CPU deployment not established; bath/kitchen not in advertised inference categories. | Strong furniture research candidate. Do not mark active, request access or install a heavy runtime until license, weight sizes, CPU performance and coverage independently verified. |
| [Architect-Ant](https://arxiv.org/abs/2606.10953) | Room-specific furnishing with editable coordinate DSL, trained vision-language model and furniture annotations. | Particularly relevant to academic CAD; no usable released local weights/runtime verified. |

No universal, licensed, verified, CPU-ready model covering actual arbitrary parcels, multi-storey codes, complete editable furnishings was established by this investigation. Do not misrepresent 2D image recognition (e.g. CubiCasa) as furniture generation. Do not insert fixed decorative symbols and call them trained furnishings.

## Actual path and acceptance

Uploaded CAD -> existing independent site witness/metric origin -> fixed supported program prompt -> local trained Text2Floorplan subprocess with pinned weights -> raw output JSON -> separate vector check -> undistorted rotation/translation on confirmed polygon -> verify final containment -> layered source-XY DXF + transparent CAD screen -> hash and audit/readback. No silent fallback when this model is selected. If model is not configured, existing experimental geometric route is explicitly labeled as such. Models do not set approval flags.

Install/test on Windows: from the PR checkout run `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-learned-studio.ps1 -Port 8769`. Downloads upstream code, CPU dependencies and public CLIP encoder once, outside Studio's own Python 3.12 environment. The upstream Python 3.14 environment is separate. Subsequent launch can use `-SkipSetup` after setup succeeds. The model's source and inference checkpoint are checked; model/data terms and dependencies are the user's local research installation, not bundled assets. Actual install/live inference is NOT yet verified on the user's laptop.

Acceptance evidence is layered:
1. Authored vector and intentionally invalid fixtures (not ML results): host relationships, access, exact areas, irregular parcel, non-metre source units, editable CAD readback, process/no-fallback admission.
2. Published example from upstream: parse and CAD conversion against the user's archived site witness, not a new inference; confirmed metre assumption retained. No private vertices or data exported to Git.
3. On actual laptop: upload actual DWG, verify one known real edge length to disambiguate declared inches vs metres. Click model generation; record SHA, model/weight hashes, seed, raw JSON, times, rejection reasons and native DXF. Check all source-frame geometry in AutoCAD. Reject if real inference was not executed, when the source extends beyond bounds, if semantic rooms missing, or if CAD readback disagrees.
4. Furnishing experiment only after step 3: select ready trained model with permitted weights and a headless output of object class, footprint and orientation in the same SI room frame. Use actual room polygons/openings, not only an image. Verify each object contained in its room, collision and door swing/clearance, path to usable objects, type-specific required fixtures. Report missing types and UNVERIFIED circulation rather than claim completion. Export accepted objects as editable A-FURN blocks/layer; no manually generated furniture placement or false placeholders. Test on private data only locally.
5. Native parcel-conditioned generation, multi-unit, common MFEB Coordinator, R1/R2/R3, independent Critic and architect preferences remain separate evidence gates. Compare common problems with no output in denominator and do not reuse Selector as final evaluator. H25 remains frozen. Professional approval requires independent human/regulatory validation.

### Recovery increment: request-driven comparison (MFEB-RECOVERY-R01-R02)

On the pinned upstream revision, the CLI supports the four documented prompt
conditions (size, bedrooms, bathrooms, balconies); the parser also recognizes
zero balconies. The new private request adapter exposes bounded values for
these conditions, preserves the initial 2/1/1 defaults and rejects raw prompts
and unknown fields. Target net area is a **selection preference**, not an
input condition of this pretrained model. Explicit bedroom/kitchen minimums
are checked against independently measured clear polygons. No local code
generates room layouts or furniture.

Each job attempts the two existing seeds under the unchanged per-attempt CPU,
memory and wall-time caps. It checks full-parcel containment, the direct
exterior approach within the true site, exact requested room counts and user
minimums; exact duplicate geometry is not offered twice. Accepted plans are
ordered lexicographically by access-through-bedroom proxy, direct-exterior
window proxy, requested area deviation, distance from entry and seed.
The ordering is deliberately not a learned architect preference or a
professional quality score. The source-frame DXFs, raw vectors, comparison,
per-option reports and preview are individually hashed; previous best-option
file names remain compatible. The front-door approach and inferred door
swings are geometric drafting evidence, not accessibility compliance.

Existing Windows installation: close the old Studio terminal, pull the
PR69 branch with fast-forward only, run the existing
`scripts/start-learned-studio.ps1 -SkipSetup -Port 8770`, then open
`http://127.0.0.1:8770/plan/`. Upload the original file, confirm the real
drawing unit if needed, select program and optionally area targets/minima,
then use the learned generation button. Select another accepted option if
available and download its native coordinate DXF and comparison JSON.
Two model attempts can take longer than the old first-match path.

Not delivered: a boundary-conditioned pretrained generator, learned
furniture, free-topology MFEB Coordinator/Repair, arbitrary sites/entrance
sides, setbacks, professional CAD sheet or code approval. The existing
Text2Floorplan CPU path remains the explicitly labeled limited learned concept route, and never calls the deterministic engine on failure.
Graph2Plan/FLOORA/ATISS/SemLayoutDiff are not installed or enabled by this
increment; model/runtime/rights qualification remains a separate gate.
