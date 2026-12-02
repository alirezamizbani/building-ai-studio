# MFEB — approved corrective design, 2026-12-02

**Decision:** APPROVED_FOR_IMPLEMENTATION by project owner in conversation on 2026-12-02. This approves the design direction, not completion, benchmark acceptance, production deployment, professional architectural approval or merging existing PRs.

## Authority and baseline
- Preserve the frozen MFEB V3.2 master (M01–M08, S01–S16, 150 functional families, H0–H5, R1–R3, independent LAB). This document supplements, not replaces, its authoritative artifacts.
- Runtime reference: PR #59, `d2496a8b5de39ed04b0a4bbdbfe07b270717e166`. Its eight queried PR workflows were successful at audit; this does not establish architectural quality or full master coverage.
- Keep the existing ten-module ownership, public contracts, SI units, stable identity, independent verifier and prior evidence. Follow the existing [G0–G9 execution lock](MFEB-RUNTIME-RECONCILIATION-01.md); all mandatory gates remain open unless supported by evidence. Reconcile this plan against that lock before each implementation slice.
- PR #57 and #58 are sibling developments, not assumed present in #59. Reconcile at file/contract/test level; no wholesale merge. H-drive reconciliation requires actual local access.
- Local/free-first operation. No mandatory external model API or Codex at product runtime. Reuse existing code before introducing dependencies. Do not remove the bounded baseline until replacement and regression tests pass. No hidden fallback to sample geometry.

## Approved corrections and executable acceptance

| ID / gate | Defect and design correction | Implementation targets (existing owners) | Acceptance evidence |
|---|---|---|---|
| C00 / G0–G1 | Fragmented branches and stale documents. Pin one runnable integration baseline; map actual 150 family implementations and explicit gaps, reconcile research/Studio/H and regenerate current-state evidence. | docs/architecture, gateway, existing CI and tools | Exact SHA, per-family entrypoint/contract/test mapping, full regression, no loss of source/evidence; unresolved local access explicit. |
| C01 / G2 | Fixed six-role PlanBrief versus area-only SpatialProgram. Establish confirmed immutable problem P and shared typed spatial graph with variable instances, area ranges/targets, allowable levels, geometry domain, hard/soft rules, typed adjacency/access/visibility, source transform and provenance. Compile supported subset to solver. | building_model/brief.py, spatial_program.py, plan.py, zoning.py, spatial_snapshot.py, contracts | Variable program and non-residential fixtures, same-P identity, explicit unsupported operations, no silent default or requirement relaxation; independent predicate checks. |
| C02 / G3 | Missing general IEM. One stateful Coordinator dispatches typed deterministic tools and bounded optional model proposals; track candidate/version, budget, cancellation, stale/duplicate replies, decision/evidence log, failure cause and next action. Requirements, site, strategy, spatial, design, critic and repair are responsibilities, not seven mandatory LLM processes. | gateway/plan_service.py, program_execution.py, program_contract.py, architect_assistant.py, design/plan_job.py, existing module 06 ports | Runnable A/B/C with same resource accounting; real local Qwen-to-confirmed-problem integration; negative stale/missing/forged evidence; no arbitrary commands or verifier bypass. |
| C03 / G4 | Fixed band topology. Generate admissible graphs/partitions, compile to constrained geometry (CP-SAT and Shapely), use alternative organization hypotheses (linear, central, courtyard, clustered, L-shaped etc.) only where supported, apply graph mutations within constraints, deduplicate equivalent layouts. | design/topology.py, layout_strategy.py, search_identity.py, plan_solver.py, program_zoning.py | Distinct accepted topology and spatial metrics for eligible problems; benchmark diversity against baseline at matched budget; no artificial variations or assertion of general graph embedding. |
| C04 / G4 | Allocation/zoning is not multistorey design. Hierarchically solve envelope, capacity, allocation, vertical cores, accessible horizontal circulation, unit boundaries and interior spaces, physical elements and inter-level consistency. Use bounded coarse-to-fine refinement with hard predicates rechecked, area intervals rather than gratuitous exact target equality. Backtrack to originating level. | program_allocation.py, program_zoning.py, canonical model, verification/program_check.py, zoning_check.py | A fully specified 26-unit residential test with real unit plans and vertical/horizontal circulation, independent readback; also school/commercial fixtures and impossible cases; distinguish land area from total gross area. |
| C05 / G5 | Geometry-valid is not high-quality. Hard predicates first; comparable independently recomputed performance metrics second. Measure usable area, travel/access, privacy proxies, orientation and daylight only when inputs permit; retain Pareto alternatives. | verification/plan_check.py, plan_compare.py, verdict_adapter.py, design objectives | Known metric fixtures, invalid candidate exclusion, metric provenance and sensitivity, UNVERIFIED for missing inputs. Illustrative weights only; no default scoring weights before validation (D4). |
| C06 / G6 | Only scoped portal repair. Structured defects with subject IDs and causality; R1 local repair, R2 partial re-solve/frozen unaffected elements, R3 backtrack strategy/allocation; bounded search and conflict diagnosis. | design/portal_repair.py, plan_solver.py, program_zoning.py, coordinator and verifier adapters | Preserve independently rejected V1; automatically generate V2 accepted under identical P/hash, immutable version/evidence trail. Natural defects and negatives; compare targeted repair to matched blind retry. Never weaken requirements to pass. |
| C07 / G7 | No verified learning loop. CAD-native geometry extraction first, optional image/PDF OCR/segmentation with confidence and human confirmation; normalized dataset and graph retrieval, lightweight learned ranking before larger generative models. | drawing/universal_input.py, site_scale_witness.py, module 07 learning/evaluation ports | Dataset rights/provenance, separated train/dev/holdout by building/source, leakage checks, retrieval and ranking ablation; improve diversity, validity or solve time on unseen cases at matched resources; no unverified model authority. |
| C08 / G8 | Two spatial paths and evidence archive are not one editable model. Extend existing canonical model with shared Project/Site/Building/Storey/Space/Wall/Opening/Core/relations/version IDs; transactional SQLite project persistence, migration, reversible changes and evidence linkage. IFC is interchange, not compulsory internal schema. | building_model, gateway/study_archive.py, program_contract.py, exporters, verification | Restart editable project; model/version/preview/export exact linkage; stale results invalidated; round-trip independent geometry and identity; edit/undo/redo and corruption negatives. |
| C09 / G8 | UI organized around technical tests. Task-first workspace: assistant left, source/design canvas center (north-up only when true north is established), context inspector right; selection, layers, level navigation, source vs generated distinction, progress and accessible errors, compare, edit and export. Advanced evidence collapsed, not removed. | frontend/plan.html, plan.js, plan.css, spatial-view.js, study-history.js, gateway | Actual representative source upload, visible calibrated overlay, chat clarification/application, multilevel view, stale indication, scoped edit and export; browser and independent desktop/mobile human acceptance, no mock screenshot claim. |
| C10 / G8 | CAD/BIM execution not integrated end-to-end. Use thin existing AutoCAD/ezdxf adapters and evaluate IfcOpenShell/Revit API/OmniBridge only after version/license/security/readback checks. | module 08 exporters and app adapters, gateway authorized transport, module 10 | Exact accepted model rebuilt and independently read back in actual licensed applications, stable IDs, no arbitrary command execution; failure closed, no professional approval. |
| C11 / G9 | CI is not scientific product acceptance. Independent protected A/B/C comparison with equal inputs, compute budgets and fixed eligibility; record valid solves, diversity, performance metrics, false accepts, repair success, runtime and memory. | existing LAB, tools/plan_acceptance.py, independent benchmark harness | One official benchmark per day per existing rule; no holdout tuning, no synthetic repair counted as natural success. Report actual results including UNKNOWN, unavailable and failures. No claims of completed MFEB while mandatory gates open. |

## Implementation sequencing
Follow S0 and the smallest S1/S2 end-to-end slice of the existing lean policy before broad expansion. See Revision 1 D6 for the delivery slices; G0–G9 remain acceptance gates, not sequential isolated implementation departments. Each slice must include an actual user-facing path where relevant. Avoid a giant rewrite, empty packages and speculative agents. Keep solver and verifier independent. Use a single local entry point and explicitly versioned typed tool calls.

## Research and technology candidates (not adoption approval)
- Graph2Plan, G2PLAN, WallPlan, House-GAN++ and constrained mathematical layout optimization: investigate graph-conditioned proposals, diversity and iterative refinement; validate applicability against our own benchmarks.
- OR-Tools CP-SAT assumptions/conflict diagnosis and bounded neighborhood search: scoped repair, with no assertion of minimal conflict sets.
- ResPlan (https://github.com/m-agour/ResPlan) and CubiCasa5K (https://github.com/CubiCasa/CubiCasa5k): candidate datasets only, subject to licensing, provenance and domain coverage.
- Existing Pydantic, OR-Tools, Shapely, ezdxf, SQLite and Ollama preferred. Evaluate NetworkX, pymoo, OpenCV/PyTorch, IfcOpenShell and buildingSMART IDS only on measured need. IDS is information-requirement checking, not complete engineering compliance.
- Task-first UX, visible status, user control, error prevention, and language matching the architectural task.

## Release and evidence policy
No code or master artifacts are modified by this approval document. All corrections are approved design requirements, implementation status remains separately tracked. No dependency adoption, model training, official evaluation, deployment, or merge is implied. Every implementation PR records exact base/head, changed owners, tests/negatives, evidence and remaining limits. Development tests must not be relabeled as official acceptance. Existing historical evidence remains immutable.

## Revision 1 — executable refinement after design critique (2026-12-02)

**Scope:** design refinement authorized by owner. Existing C00–C11 and G0–G9 remain identifiers, not a second roadmap. Normative precedence: frozen [master](build-baseline/MASTER-INTEGRATED-TECHNICAL.mmd), [research corrections R-01–R-07](build-baseline/RESEARCH-CORRECTIONS.md), [lean policy including F01–F10](build-baseline/LEAN-BUILD-POLICY.md), then this implementation refinement. No new top-level package, state owner, global schema, or mandatory LLM agents. If conflict is discovered, stop promotion and reconcile explicitly. This revision replaces the illustrative H-level sequence from the discussion, not the master.

### D1 — source reconciliation and minimal shared contracts (C00/C01/C08)
Pin PR59 d2496a8 as an audited Git candidate, NOT a released integration baseline. Compare PR57/58, research and H with actual source/test witnesses. Preserve local uncommitted changes and both histories. No local access => H reconciliation BLOCKED. Use existing Pydantic contracts and additive internal adapters; do not break PlanBrief/BuildingPlan or replace snapshot digest.

The following are field-level design contracts, not invented implemented classes. Before each slice, map to existing symbols, freeze only active interfaces, and add compatibility tests.

| Record | Required semantics and fields | Owner/validation |
|---|---|---|
| ProblemRevision | problem_id, revision, canonical P_hash, source/authority refs, profile, B/S/R/H/F/U per master; explicit confirmed domain and immutable hard rules; optional objectives separate | 05; 01 validates types; 03 confirmation |
| SiteDomain | allowed polygon/multipolygon, exclusions, source hash, source-to-SI/world transform, units, independent dimensional witnesses, true-north status, constraints with authority | 04 extracts, 05 confirms, 10 independently checks |
| SpaceSpec / instance | stable logical ID, parent/group, count or explicitly bounded multiplicity, area_min/target/max (m²), shape/profile, minimum clear dimensions, permitted levels, required/optional presence, provenance | 05; no unconfirmed inferred rules |
| RelationSpec | unique ID, endpoints with explicit quantifier (each/any/pair), direction, kind (desired adjacency, access, visibility, dependency, incompatibility), hard/soft, threshold and units, scenario | 05; distinguish desired from physically measured relations |
| Predicate/Objective | rule ID, target, original semantics, applicability, authority/edition, method/scope, hard vs soft, bounds, units, unknown policy; soft target and direction separately | 01/05; 10 expands original P to required checks |
| Candidate / diagnostic | candidate branch/version/parent, P_hash, profile/encoding hash, stable element identities and local/world frames, physical geometry and hosts, content digest, search signature separate from lineage | 05 stages; malformed assignment stays diagnostic, not canonical |
| Result / defect | task/attempt IDs, candidate version/content/P/checker hashes, check-instance ID, PASS/FAIL/BLOCKED/NOT_APPLICABLE, measured values and uncertainty, evidence refs, affected entities, severity, supported cause hypotheses | reuse VerificationResult; 10 owns independent verdict |
| ChangeSet / repair | parent version and expected revision, typed operation, affected and fixed sets, preconditions, predicted effect, allowed scope, actual changes, budget, result lineage | 08 proposes, 05 applies CAS, 10 verifies |
| Artifact / operation | model hash, target identity/version, transform and loss manifest, authorization, exact readback and output digest | 02 brokers, 08 maps, 10 verifies |

Numerical semantics: SI exact decimal/rational inputs where possible, dimensioned tolerances derived from source and arithmetic (not solver grid or legal waiver); preserve input units and transforms. Net room, circulation, wall solid, shaft, void and gross definitions must not double count. Required unknown input blocks scope; confirmed requirement changes create a new P revision, never a repair. Stable entity ID, revision ID, content digest and contextual symmetry-quotiented search signature remain separate. Only valid source transforms may support geographic north. Transactional persistence reuses study_archive facilities incrementally; referenced blobs immutable, foreign keys, CAS, outbox, lease settlement and recovery per R-01/R-05.

### D2 — actual IEM decision algorithm (C02/C06)
Use the four master state machines (mission, task/attempt, candidate branch, external operation); do not flatten them into one global state. 06 decides what to request; 02 alone admits, leases, accounts and settles work; 05 owns candidate writes; 10 independently verifies. Mission status is aggregate. Task acceptance and external write authorization are different gates.

Each admitted step is a typed task with original P hash, dependencies, expected revision, capability/profile, requested budget and deadline. Candidate results cannot update selected/published refs. A valid next action must be supported by capability, prerequisite evidence, authority and remaining budget. Deterministic initial policy, not an uncalibrated learned probability:

```text
on event:
  validate binding, revision, current lease and dependency refs
  ignore idempotent duplicate; reject stale/forged promotion
  settle attempt once via broker; read committed state
  if cancellation/deadline: stop new admission; reconcile external fence
  if mandatory facts missing: request clarification (WAITING_INPUT)
  if required profile/check unsupported: BLOCKED or explicit scoped partial
  if no candidate: choose first qualified hypothesis/profile in ranked frontier
  if execution failure: bounded retry only for typed transient cause
  if solver UNKNOWN: retry/refine only within remaining budget, never infer infeasibility
  if proven scoped conflict: add only justified scoped cut; backtrack to causing H level
  if malformed assignment: retain diagnostic; recompile/re-solve if admissible
  if candidate exists: obtain independent original-P predicate matrix
  if FAIL: isolate candidate; rank permitted R1/R2/R3 actions against evidenced defect
  if BLOCKED: request missing evidence/capability, not arbitrary geometry repair
  if PASS: retain verified incumbent; evaluate eligible comparable PM objectives
  if eligible better/diverse hypothesis and budget: continue bounded search
  else: select scoped verified result or honest PARTIAL/BLOCKED/UNKNOWN
  export only under exact authorized scope and pre/post readback
```

Priority: mandatory facts/evidence -> valid candidate production -> evidenced hard-defect reduction -> qualifying Pareto alternatives. Within repair candidates, order by cause support, master lexicographic violation vector V(P), impact scope, estimated deterministic cost and stable tie-break; use calibrated probabilities only after validation. Reject no-op/repeated search signatures; retain accepted incumbent. Reserve compute before dispatch; charge actual overrun and stop new admission. Stop on objective satisfied, cancellation, deadline, budget, empty admissible frontier or preregistered stagnation. All transitions record reason, action, refs and measured costs. Reuse 02 execution and 06 routing; no mandatory language call in deterministic solve/repair. Local Qwen proposes only typed data/hypotheses, never evidence, geometry authority or arbitrary tools.

### D3 — generative spatial operations and hierarchical solving (C03/C04)
Official H mapping: H0 site feasibility; H1 zoning/topology; H2 space allocation; H3 polygons; H4 access; H5 elements. This corrects the earlier illustrative sequence. Shared interface variables include permitted domain, level capacities, cores/shafts, reserved circulation, boundary/portal interfaces, unit parents and required relationships. Every subproblem binds same P and upstream version. If H4 conflicts with H1 or H2, propagate a typed conflict to the implicated owner; do not just retry H4. H5 changes must recheck upstream predicates.

Topology hypotheses are typed graphs/partitions, not predetermined floorplan images. Seed patterns are optional search starts. Candidate operators below reuse master ROM verbs where applicable. Apply only if supported profile, stable identity mapping, multiplicity, required anchors and original P remain intact; record exact delta. Distinguish change to desired graph (never unauthorized) from change to realized/proposed graph.

| Operation | Domain | Effect / check |
|---|---|---|
| Partition/repack region | H1/H2 | split/merge zones, reassign instances without changing required counts |
| Insert/relocate connection | H1/H4 | propose alternate access route; check allowed edges, portal host and physical clearance |
| Change topology | H1 | modify realized adjacency/order/core relationship; preserve mandatory desired relationships |
| Move/resize/reshape space | H3 | alter region within allowed domain; area and minimum dimension bounds |
| Reallocate space | H2 | change permitted level or unit parent; capacity/relations/vertical dependencies rechecked |
| Rebuild circulation/elements | H4/H5 | recompute free-space path and walls/openings/cores with physical consistency |
| Change strategy | H0–H2 | choose different feasible envelope/organization under unchanged P, not relax regulations |

Compiler path: existing rectangle CP-SAT first, optional connected-cell profile only after scope and measured resource qualification (master R-02/F05 rooted flow). For grid cell assignments, each cell belongs to at most one space, area lower/upper limits apply when present, root flow proves connectivity, and adjacency/access remain distinct. After exact polygon realization, independent original-P tests check connectivity, overlap, containment, widths, wall/portal coverage and actual free-space routes. Coarse-to-fine restricted regions use fixed or explicitly released interfaces; recompile each grid; conservative inner model failure is not global infeasibility. No cut without scoped proof. For multi-level buildings align cores, actual stairs/lifts/landings and access routes; model physical openings and holes, stacking and required constraints. Rectangular reserve alone is never a stair. Design scope expands from single building to multiple blocks only with qualified domain and tests.

Diversity: compare realized graph (typed edges and roles), contextual symmetry and physical geometry (e.g. normalized area symmetric difference), not candidate hash or random seed. Report non-equivalent accepted candidates and count of comparable eligible cases; avoid forcing alternatives when only one solution proven/known. For problems with independently witnessed three distinct feasible topologies, initial DEV demonstration requires three independently accepted non-equivalent options; the threshold is a proposed capability gate, not evidence that every building admits three.

### D4 — quality, repair and concrete learning targets (C05/C06/C07)
PM uses master MetricSpec with unit, scenario, applicability, fidelity, interval uncertainty and method hash. Examples: net/gross ratio, weighted path length with unreachable required route as FAIL, area deviation, physical facade exposure proxy, privacy path/visibility proxy. Only eligible candidates compared on equal P/method/scenario. No compensation for hard failure. Keep vector and Pareto set; no default aesthetic score. The earlier 25/20/20/15/10/10 weights remain illustrative only, not a release decision. Weight calibration uses DEV/VALIDATION with blinded independent architects, rubric and disagreement; unknown metrics excluded from ranking only with explicit comparable scope, never from required checks.

ROM R1 keeps external interfaces and unaffected entities fixed; R2 re-solves a dependency-connected neighborhood, releasing only listed interfaces; R3 changes strategy or allocation under same P. Defect-to-action rule table: aperture width/host defect -> scoped R1 if feasible; room fit/route conflict -> R2 if affected boundary permits; proven allocation/core/topology contradiction -> R3 or causal H-level backtrack. Evidence gaps -> BLOCKED; runtime failure -> operational recovery. If no justified action, stop. Record affected IDs and postconditions; independently verify full required matrix. One scoped repair can prove existence but not general improvement. Natural/injected defects reported separately and compare against blind retry.

| Learning task | Labels/features | Baseline and measurable evaluation |
|---|---|---|
| CAD/image interpretation | verified walls, openings, rooms, scale and source geometry; input-specific confidence | native parser / classical CV; class precision/recall, IoU, dimension error and abstention on grouped unseen projects |
| Graph retrieval | confirmed program, domain, graph constraints, provenance | deterministic filtered retrieval; Recall@k on relevant labeled examples plus downstream independently valid solve rate |
| Strategy ranking | P/profile features and measured solve outcomes/quality | deterministic heuristic vs lightweight ranking; paired valid-solves, diversity and resource use |
| Repair action ranking | evidenced defect, action, parent/child outcome | deterministic D2 policy vs learned ranker; matched natural-repair success and cost; avoid labeling mere correlation as cause |
| Generative model (later) | licensed geometry/graph datasets | optional proposal source; ablation vs existing non-ML generator; no promotion without downstream verifier |

Licensing and domain-specific coverage before data admission, split by project/derived family, deduplicate before split, no holdout or private-source leakage. Train locally only after resource qualification on target 32GB RAM/12GB GPU class; exact compute caps from measured runs, no fabricated training time. Frozen data/model manifests, rollback and opt-in learning; learning cannot alter authoritative constraints. Do not start large generative training until lightweight task demonstrates benefit.

### D5 — measurable acceptance protocol (C00–C11)
These are proposed DEV engineering invariants and test definitions, NOT changes to the protected official benchmark or jurisdictional standards. Freeze a machine-readable run manifest before each comparison: exact SHA, cases and labels, scope, seed list, resource caps, profile/encoding/checker hashes, expected outcomes, eligibility, tolerance rationale, metric methods and quantitative promotion target. Select numeric resource limits and improvement margins on DEV/VALIDATION from measured baseline, then freeze before DAILY/FINAL_HOLDOUT; if not qualified, status is THRESHOLD_NOT_QUALIFIED and no quality promotion. Never choose margins after seeing protected results.

| Capability | Minimal pass/fail witness and threshold |
|---|---|
| Trace/reconcile | 150/150 registry entries classified with actual symbol/test evidence or explicit gap; classification not implementation; 0 unexplained deltas promoted |
| Problem/model | 100% active fixture requirements round-trip; 0 silent defaults, stale accepts or unauthorized hard changes; variable space counts and at least one nonresidential supported fixture |
| Broker/verifier | exactly 1 settled accepted outcome per logical task; 100% required predicate instances accounted once; 0 promotions with missing/stale/duplicate/wrong-subject or forged verdicts |
| Source scale | 100% scoped unit-equivalence fixtures within predeclared dimensioned bound; deliberate 1000x mismatch rejects, missing witness blocks |
| Generative topology | 3 accepted non-equivalent options for prequalified three-witness DEV cases; zero invalid counted; paired diversity and valid-solve results reported across all eligible cases |
| Multi-level physical | fully specified 26-unit case: exactly 26 required units, every mandatory area/access/core/level predicate checked, zero overlaps and unauthorized deviations; plus positive/negative multi-level fixtures and later domain-general cases |
| Quality | independently recomputed metric results agree within predeclared method-specific bound, 0 hard failures admitted to Pareto set; blind review and predeclared improvement margin required for quality claim |
| Repair | at least 1 real independently FAIL -> automatic same-P V2 scoped PASS witness before expanding; zero new mandatory failures, 100% lineage/evidence retained; matched multi-case R1/R2/R3 vs retry before claims per level |
| Learning | paired held-out effect with uncertainty, no reduction in mandatory safety/validity; positive predeclared margin in at least one target metric required for promotion; otherwise retain baseline |
| Persistence/UI | 100% required scripted journeys pass, including restart/edit/undo/redo, stale view, corrupted source and unavailable model; 0 source/model/preview/export identity mismatches; independent human tasks measure completion, time, errors and friction against baseline |
| CAD/BIM | every supported entity/ID and required physical invariant round-trips within documented dimensional bounds; 0 unauthorized writes; unsupported/lossy features explicit, uncertain mutation fenced |
| Scientific | all predeclared A/B/C configurations actually runnable before comparative claim; unavailable stays unavailable. Zero observed false accepts on adversarial acceptance set required for scoped release (not proof of zero population risk). Full regression with explicit platform exclusions and 0 unexplained failures; no official benchmark invoked here. |

Report numerator/denominator separately (valid solution, proper hostile handling, false accept/reject, repair-eligible), paired differences with intervals when sample supports, per-family regressions and wall/CPU/RAM/GPU/model calls. Equal budgets include language and repair resources; compare A, B and C without altering original problem. One official daily slot per master; development not counted as official, no tuning on FINAL_HOLDOUT.

### D6 — delivery slices and complexity control (all C)
Keep the existing S0 and S1/S2 lean-policy prerequisite before expansion. Delivery slices below overlay, not replace, G0–G9 and C00–C11. Every active slice is one user-visible path through applicable 03/04/05/06/08/10 with independent LAB evidence, not a horizontal rewrite.

| Slice | User-visible deliverable | Dependencies / stop rule |
|---|---|---|
| V0 | reconciled, pinned runnable candidate and clear capability report | G0/G1; record H access gap; cannot claim full reconciliation without H |
| V1 | existing bounded site-to-plan with real source scale, Coordinator B and same-P repair C | existing S1/S2, F01–F08, G2/G3/G6 active scope; prove rejected V1 -> verified V2 and A/B/C DEV before broad expansion |
| V2 | variable-space generic plan on qualified site with actual accessible layout | V1 and C01/C03; support one profile at a time; variable counts and distinct accepted topology |
| V3 | multilevel unit layouts, physical circulation and coordinated cores | V2, C04; 26-unit witness plus negatives; no area-only completion claim |
| V4 | broader graph strategies, measured quality and R2/R3 | V2/V3 affected scope; PM/ROM ablations and independent review |
| V5 | scoped CAD/image understanding and learned ranking | frozen baseline, qualified data/compute and matched ablation |
| V6 | editable persisted project, native CAD/BIM roundtrip and qualified release | persistence/UI introduced incrementally earlier; final actual Windows and user acceptance, G9 protected evaluation |

Per slice: identify concrete product defect -> reproduce -> map existing symbols -> define smallest change and DEV manifest -> implement -> run regression and independent witness -> promote only evidenced scope or leave BLOCKED/PARTIAL. No speculative classes, parallel coordinators, hidden fallback, extra PR for paperwork alone, or counting function/agent totals as success. Preserve previous working path and rollback. User workflow from C09: source upload and evidence state, chat clarification/confirmation, canvas aligned to source frame, compare accepted options, selection-to-typed ChangeSet, preview/verify/commit or reject, undo/redo via immutable lineage; exact source/model binding, progress and cancellation, collapsed technical evidence. The user must not have to understand solver names. Validate actual user task outcomes rather than screenshots alone.

**Next execution:** S0 reconciliation and the smallest S1/S2 vertical path under the existing lean policy; no new general architecture design needed. All thresholds and interfaces here are design targets, not executed results. This edit does not certify G0–G9, run CI/official evaluation, install dependencies, alter frozen master, or merge any PR.
