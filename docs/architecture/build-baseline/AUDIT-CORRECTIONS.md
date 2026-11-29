# Build baseline — audit corrections FIX-01 through FIX-05

Pinned source: 00a271d6f08b8c7116343150e04336513a64e1b5. This is a design freeze on the documentation branch, not a source implementation, scientific qualification or product release. Product module ownership and original V8.4.3 gates prevail. The corrected master preserves the original V8.4.3 prefix and the previous full source remains available in Git history.

## FIX-01 — traceability
[TRACEABILITY.json](TRACEABILITY.json) maps 150 families and 400 registry function entries to subsystem, proposed product owner, L3 mechanism, L4 family API, proposed family input/output type, implementation area and test group. All actual source symbols, exact per-function signatures, exact fixture/test IDs and evidence remain NOT_AUDITED/UNVERIFIED; no invented source mapping. Before coding each slice, fill these fields against the actual H/GitHub source and frozen public contracts. In M06.23, independent design verdict belongs to 10, orchestration to 06, release authorization/evidence join to controlled release. In M02.08/INF.05 the sole authoritative lease ledger is 02; 06 requests leases. M07.05 legacy registry name send_autocad_command means approved typed adapter, never arbitrary command execution. Distinct API names (e.g. PlanBrief/ProblemSpec, Coordinator.step/advance) require compatibility mapping, not duplicate services.

## FIX-02 — result and authority contract
A terminal execution outcome is distinct from solver, checker and release outcome. Freeze TaskRequest(task_id,mission_id,attempt_id,capability,subject_ref,problem_hash,manifest_hash,lease_id,deadline,idempotency_key). ResultEnvelope binds those identities, execution_status, typed payload or error, evidence refs and actual usage. Terminal accepted exactly once by atomic CAS; pre-lease denial is broker-owned and cannot masquerade as a successful task. Late results after deadline/cancel ignored for promotion, but retained for reconciliation when external effects possible.

| Execution or domain outcome | Required action |
|---|---|
| SUCCESS + solver FEASIBLE/OPTIMAL | Fit and candidate validation; never automatic acceptance |
| SUCCESS + INFEASIBLE_IN_SCOPE | Record proof and profile; alternative encoding/strategy if admissible |
| SUCCESS + UNKNOWN | Preserve qualified incumbent; bounded retry or partial |
| SUCCESS + MODEL_INVALID | Correct compilation, not original-problem infeasibility |
| SUCCESS + independent PASS | Exact verified candidate; selection separate |
| SUCCESS + independent FAIL | Repair proven violation or reject |
| SUCCESS + independent BLOCKED | Clarification/evidence/qualified checker; no blind geometry change |
| ERROR / TIMEOUT / CANCELLED | Recover or stop; no domain verdict; reconcile external uncertainty |
| DENIED / UNSUPPORTED | Route scope/capability/authority gap; no silent fallback |

Independent RuleResult(status PASS/FAIL/UNKNOWN/NOT_EVALUATED/NOT_APPLICABLE, rule_id, subject, method, observed, expected, unit, evidence, reason). Required IDs from original confirmed P and fixed check registry exactly once. FAIL for proven mandatory violation; BLOCKED for missing/unknown/invalid binding or failed required evaluation (execution error retained separately). N/A only with applicability evidence. Independent report cannot be forged by generator or coordinator. Do not coerce legacy GEOMETRY_PASS into full verification: adapter must enumerate checked scope and required evidence; otherwise BLOCKED. Verified, design accepted, and released artifact are separate heads; design selection is not CAD write authorization.

## FIX-03 — guarded state machine and repair
Transition table is a design target. Every transition requires matching mission/attempt/subject and immutable manifest; unexpected event -> typed rejection/no mutation. Branches marked retry/search are subject to explicit budget and no-admissible-action checks; no transition on exhausted budget other than typed stop or external reconciliation. CHECKPOINT_STATE means the validated stored state, not arbitrary jump. Terminal states immutable; later work requires new mission or authorized revision. COMPLETED design-only differs from COMPLETED released artifact by explicit deliverable type. A terminal record carries scope, reason, accepted/verified refs and unresolved issues.

| State | Event | Guard | Next state | Effect |
|---|---|---|---|---|
| IDLE | SUBMIT | authorized mission | INGESTING | pin request/manifest |
| INGESTING | INPUT_READY | source and typed input valid | FORMULATING | build immutable problem proposal |
| INGESTING | NEEDS_INPUT | missing mandatory facts | WAITING_INPUT | request clarification |
| FORMULATING | NEEDS_INPUT | unresolved scope or conflict | WAITING_INPUT | request clarification |
| WAITING_INPUT | CONFIRMED_INPUT | authority and new problem hash | FORMULATING | new revision; invalidate stale work |
| FORMULATING | COMPILE_READY | coverage, scope and qualified profile | SEARCHING | admit solve |
| FORMULATING | UNSUPPORTED | no qualified alternative in budget | BLOCKED | explicit scope gap |
| SEARCHING | CANDIDATE | structurally valid candidate or typed diagnostic | EVALUATING | stage valid data; route proven fit defects to repair; never promote malformed draft |
| SEARCHING | INFEASIBLE_IN_SCOPE | proof applies to exact encoding | SEARCHING | alternative admissible profile or bounded stop |
| SEARCHING | UNKNOWN | budget or inconclusive solve | SEARCHING | retain feasible witnesses; retry only if admitted; otherwise stop |
| EVALUATING | INTERNAL_RETAIN | comparable provisional candidate | VERIFYING_DESIGN | independent original-P check |
| EVALUATING | DEFECT | proven defect or explicit exploratory hypothesis | REPAIRING | select typed bounded repair |
| VERIFYING_DESIGN | PASS | bound complete mandatory checks | WAITING_REVIEW | shortlist; exact candidate |
| VERIFYING_DESIGN | FAIL | bound proven violation | REPAIRING | diagnose; no acceptance |
| VERIFYING_DESIGN | BLOCKED | required evidence unavailable | WAITING_EVIDENCE | qualified checks or clarification |
| WAITING_EVIDENCE | EVIDENCE_READY | matching manifest and subject | VERIFYING_DESIGN | recheck |
| WAITING_EVIDENCE | EVIDENCE_UNAVAILABLE | no qualified path | BLOCKED | preserve scoped evidence |
| REPAIRING | CHILD_READY | structural consistency passed; same P | EVALUATING | new immutable unverified child; classify remaining fit defects and recheck |
| REPAIRING | NO_ADMISSIBLE_REPAIR | no allowed branch or exhausted budget | PARTIAL | preserve valid prior head |
| WAITING_REVIEW | DESIGN_APPROVED | required review and selection bound | ACCEPTED_DESIGN | record accepted design only |
| WAITING_REVIEW | REJECTED | explicit rejection | SEARCHING | other candidate if admitted; otherwise stop |
| ACCEPTED_DESIGN | NO_EXPORT_REQUEST | deliverable scope satisfied | COMPLETED | design result only; not artifact release |
| ACCEPTED_DESIGN | EXPORT_REQUEST | mapping preflight eligible | WAITING_OPERATION_APPROVAL | exact operation preview |
| WAITING_OPERATION_APPROVAL | OPERATION_APPROVED | fresh exact destination, state, scope | EXPORTING | stage operation and admit |
| WAITING_OPERATION_APPROVAL | REJECTED_OR_EXPIRED | no external effect | PARTIAL | preserve accepted design; no write |
| EXPORTING | ACTUAL_STATE | matching operation and actual persisted target | VERIFYING_ARTIFACT | independent readback |
| EXPORTING | UNCERTAIN_EFFECT | possible external write | RECONCILING | fence retries |
| VERIFYING_ARTIFACT | PASS | pre/post evidence + current authority join | COMPLETED | CAS publication manifest |
| VERIFYING_ARTIFACT | FAIL_OR_BLOCKED | external effect exists | RECONCILING | quarantine/reconcile; no publish |
| RECONCILING | KNOWN_ABSENT_OR_SAFE_COMPENSATION | evidence and renewed approval | WAITING_OPERATION_APPROVAL | new preview if retry allowed |
| RECONCILING | KNOWN_COMPLETE | actual target known and fresh admissible check reason | VERIFYING_ARTIFACT | readback without repeat write |
| RECONCILING | PERMANENT_FAILURE | no admissible new evidence or safe correction | BLOCKED | quarantine; retain durable recovery fence |
| RECONCILING | UNKNOWN_OR_UNSAFE | cannot safely resolve | BLOCKED | retain recovery fence |
| ANY_NONTERMINAL | RUNTIME_ERROR | typed retryable failure with budget; no uncertain external effect | RECOVERING | no domain verdict |
| RECOVERING | RECOVERED | pinned checkpoint valid | CHECKPOINT_STATE | resume prior admissible stage |
| RECOVERING | UNRECOVERABLE | no safe retry | FAILED | preserve evidence |
| ANY_NONTERMINAL | CANCEL_OR_LIMIT | no unresolved external side effect | CANCELLED_OR_PARTIAL | settle leases; never claim infeasible |
| ANY_NONTERMINAL | CANCEL_OR_LIMIT_WITH_EXTERNAL_UNCERTAINTY | external side effect possible | RECONCILING | fence and resolve before terminal |

Repair contract: RepairAction(operator,base_plan_ref,problem_hash,typed_parameters,affected_ids,allowed_scope,preconditions,budget,expected_effect). Pure proposal -> broker-admitted task -> staged child -> physical fit -> canonical structural/invariant check -> CAS new immutable child. Compute dependency closure from actual change; recompute all required checks before promotion. Every operation checks exact parent, original P, authority, limits and finite typed parameters. If precondition fails, no mutation. If postcondition fails, abort or retain structurally valid unverified exploration branch; never overwrite accepted head. All operators must preserve unchanged external scope; re-evaluate actual effects, not predicted effects. No unsupported automatic repair.

| Operator | Parameters (proposed) | Additional preconditions | Effect/recheck | Test groups |
|---|---|---|---|---|
| MOVE_SPACE | space_id, dx_m, dy_m | same parent; movable; finite translation; within authorized change scope | translated footprint; rebuild incident walls/openings, topology, circulation and metrics | T10,T03,T04,T05,T06,T07 |
| RESIZE_SPACE | space_id, target_area_m2 or typed boundary change | positive area; allowed dimension range; unlocked boundary | re-solve shared boundaries and adjoining spaces; recompute net area | T10,T03,T05,T07 |
| RESHAPE_SPACE | space_id, target polygon or boundary edit | valid frame/rings; allowed profile; no unauthorized split | realize and validate geometry/hosts/clearances | T10,T03,T04,T06,T07 |
| REALLOCATE_SPACE | space_id, permitted_zone_id, strategy_ref | zone permitted by same problem; movable space | reallocate affected neighborhood; recompute required relationships | T11,T03,T05,T06 |
| REPACK_REGION | region_id, affected_space_ids, profile_ref | region and scope authorized; fixed neighbors pinned | bounded re-solve with unchanged outside region; verify boundary interfaces | T11,T03,T04,T05,T06,T07 |
| INSERT_CONNECTION | space_pair, portal_type, width_m | connection permitted; feasible host or documented open boundary | create hosted portal; rebuild access and clearance; verify privacy | T10,T05,T06,T07 |
| RELOCATE_OPENING | opening_id, host_id, offset_m | valid permitted host; opening fits and is authorized | rebuild opening/host geometry and actual routes | T10,T06,T07 |
| REBUILD_CIRCULATION | route_scope, endpoints, clearance_profile | same required access and scenario; approved region | reserve path; reallocate affected geometry; check all endpoints | T11,T03,T06 |
| CHANGE_TOPOLOGY | strategy_ref, typed_graph_delta | mandatory edges preserved or independently satisfied; same P | compile and solve new topology; not direct canonical mutation | T11,T05,T06 |
| CHANGE_STRATEGY | strategy_ref, profile_ref, seed | qualified strategy and profile; budget; same P | new bounded solve; compare matched metrics | T12,T13 |
| RESOLVE_CONSTRAINTS | conflict_ref, equivalent_encoding_or_clarification | no unauthorized requirement relaxation; if semantic change request new confirmed P | recompile equivalent encoding or WAITING_INPUT; never silently alter same P | T11,T01,T09 |
| REBUILD_ELEMENTS | element_ids, host_profile, realization_policy | target elements and hosts valid; same P and authorized scope | regenerate elements, invalidate dependent views and checks | T10,T07,T06 |

Ranking: prefer proven defect target, admissibility, hard regression avoidance, then comparable gain/cost estimates (probability only if calibrated); else deterministic ordered operators. Candidate with unresolved mandatory rules cannot become verified. Store visited key=(problem hash, candidate content hash, operator, parameters, manifest); bounded branch count, depth, attempts, time, resources and stagnation. All limits predeclared per mission; no invented thresholds. Independent PASS for repaired child plus same-scope target defect eliminated and no new mandatory violation are required for independently proven repair. Failure is not global infeasibility.

## FIX-04 — dependency-driven build order
S0 reconcile local H and GitHub histories, current code and evidence in separately authorized mission. S1 shared contracts/units/versioning + existing planner + minimum durable task/outcome adapter + independent verifier, scoped end-to-end DXF. S2 minimal Coordinator state/lease and proven repair (V1 to V2); B baseline available, no fake PASS. S3 expand topology/cell/polygon/physical fit and qualified cognition. S4 harden durable runtime, crash/recovery and Studio/CAD readback (minimum runtime/transaction gates already precede S2). S5 independent held-out and architect review; no release beyond scope. S6 conditional irregular profiles, multi-floor, Revit, structure/MEP and controlled learning after qualification. INF and LAB from S1. Existing approved components reused; no new parallel runtime. S2 minimum Coordinator precedes repair even though S4 is full product hardening.

Acceptance: source mapping and typed schemas per slice; positive and negative fixture with exact expected outputs; unit witness, stale-version and blocked-evidence tests; bounded resource/failure tests; evidence-bound results; independent qualification. Reported prior benchmark A=8/25, B unavailable, C=5/25 is a historical report, not newly reproduced.

## FIX-05 — structural and renderer validation
Full master exceeds Mermaid defaults (maxTextSize=50000 and maxEdges=500); use offline trusted renderer, local configuration [mermaid-config.json](mermaid-config.json), and [EXECUTION-OVERVIEW.mmd](EXECUTION-OVERVIEW.mmd) for readable view. See https://mermaid.js.org/config/schema-docs/config-properties-maxtextsize.html and https://mermaid.js.org/config/schema-docs/config-properties-maxedges.html. Do not transmit private diagram to public rendering services. Config increases limits only, not proof of render success. Structural checks: original prefix preserved; unique 150 family definitions, 400 registry entries, 16 subsystem groups + external LAB, 20 invariants, 20 test groups; each trace node and L3/test reference resolves; balanced subgraph/end and no duplicate explicit node definitions. Actual Mermaid parser and full SVG rendering remain OPEN until executed with pinned local CLI and inspected. Run e.g. installed pinned mmdc -c mermaid-config.json -i MASTER-INTEGRATED-TECHNICAL.mmd -o master.svg; inspect readability, no clipping and graph completeness. No CI, tool installation, external upload or source/runtime changes authorized in this registration.

## Status
FIX-01 design trace registered; actual source/test mapping open. FIX-02 design contract frozen; adapter implementation/test open. FIX-03 transition/operator design registered; executable schemas and tests open. FIX-04 build dependencies reconciled in new normative overlay, previous diagram retained as history. FIX-05 structural checks and offline render configuration registered; actual parse/render NOT_RUN. L3/L4 principal design frozen, precise per-function specifications and scientific validation remain slice-level gates. L5/L6 not accepted. No local H changes, no main merge.


## Later normative refinement
[RESEARCH-CORRECTIONS.md](RESEARCH-CORRECTIONS.md) refines this coarse mission transition table with separate mission, task/attempt, candidate and external-operation records, precise event identity, repairable invalid candidates, numerical/scale oracle, search profiles, lab data boundaries and persistent reconciliation. The later specification controls these details; the table here is a single-active-branch conceptual projection, not the complete concurrent state machine.
