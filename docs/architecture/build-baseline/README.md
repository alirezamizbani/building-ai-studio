# Architectural intelligence build baseline — 2026-11-29

**Status: FROZEN DESIGN REFERENCE ON THIS REVIEW BRANCH.** This records the user's agreed construction reference, not a claim of completed L3/L4 executable specifications, implemented capabilities, product acceptance, or authorization to merge. No source changes, local workstation synchronization, or test execution in this mission.

## Reference hierarchy and conflict resolution
1. [MASTER-V8.4.3](MASTER-V8.4.3.mmd) preserves the retrieved 2,658-line master Mermaid text as the product architecture reference; text was reconstructed from the Library text reader, not a certified original-byte copy. V8.4 and PR #46 remain unchanged.
2. This overlay records the MFEB V3.2 functional decomposition and latest agreed L3/L4 refinements; it does not create another product architecture or mandate one service/agent per family.
3. On conflict, keep the ten product module boundaries and explicit V8.4.3 authority, broker, independent verification and release gates. MFEB identifiers are prefixed **MFEB** and must never be mistaken for product module numbers.
4. Reuse the current implementation and frozen public Foundation 1.0.0 contracts. Any schema evolution, code changes, integration, or merge is a separate authorized mission. No replacement architecture.

Product modules: 01 Foundation & Contracts; 02 Gateway & Infrastructure; 03 Studio Workspace; 04 Drawing Intelligence; 05 Canonical Building Model; 06 Generic Agent Runtime; 07 Independent Scientific Lab / controlled learning; 08 Design Factory / architectural brain; 09 Structural Engineering (future qualified domain); 10 Independent Verification.

Initial target: bounded single-level 2D residential concept design from confirmed numeric site or supported drawing and explicit program. Irregular/holed sites and additional representations are conditional expansion after scoped qualification; retain the full master target. No structural, regulatory, daylight simulation or professional approval by implication. Preserve existing CAD functions where verified. Local-first, no paid APIs, no unauthorized private-code delegation. Codex/FCC are development tools, not runtime requirements.

## Integrated mechanism
```mermaid
flowchart TD
  U[Human / Studio 03] --> I[04 Drawing intelligence / 05 confirmed problem]
  I --> C[06 Coordinator / 02 admitted task broker]
  C --> R[08 Designer: knowledge, hypotheses, strategy]
  R --> F[08 FCM: abstract problem, encoding, coverage]
  F --> S[08 H0-H5 bounded solver and realization]
  S --> D[05 immutable candidate / consistency]
  D --> E[08 PM evaluation and critique]
  E --> J{08 retention / repair choice}
  J -->|ROM bounded repair proposal| C
  J -->|provisional shortlist| V[10 independent pre-export verification]
  V -->|FAIL or BLOCKED| C
  V -->|PASS exact scope| A[Human selection and authorization as required]
  A --> X[08 mapping / 02 external operation]
  X --> B[10 actual artifact readback verification]
  B -->|FAIL or unknown external state| C
  B -->|PASS and bound release authorization| P[05 published manifest / 03 output]
  C -->|budget or unresolved issue| T[Typed partial / blocked / failed / cancelled]
  E -.-> L[07 qualified experience / candidate policy]
  L --> Q[Separate independent policy evaluation]
  Q -->|authorized pinned policy| C
  H[07 protected external benchmark] -.->|blind inputs only| I
  P -.-> H
```

01 owns shared schemas, 02 owns admission and durable result routing, 06 owns orchestration. 08 proposes/evaluates/repairs; 10 alone owns independent pre/post checks. Release is an explicit evidence+authorization join, not the internal critic's decision. All worker actions use the broker; arrows are design intent, not nested synchronous calls.

## Five L3/L4 cross-cutting models
- FCM: formal problem P=(B,S,R,H,F,U), mandatory predicates and separate soft objectives. Feasible set Omega={p: every applicable mandatory predicate true}; search Pareto candidates, never claim global optimum without proof. B=allowed site minus exclusions; reserve wall thickness and distinguish net area, circulation and occupied union. Rectangle profile first; connected-cell profile uses binary assignments a[i,c], sum_i a[i,c]<=1, area bounds and rooted flow (each selected non-root receives one net unit; root supplies selected count minus one; edges limited by both endpoints). Conservative inner approximation cannot prove global infeasibility. Exact polygon realization and independent original-semantics check follow. Separate desired adjacency, realized adjacency, access, visibility, dependency graphs. Door/portal and free-space clearance witness required; graph reachability alone insufficient. Circular erosion is scoped proxy, not code/accessibility certification.
- PM: versioned MetricSpec(method, construct, unit, direction, applicability, required inputs, scenario, fidelity, uncertainty); results bind candidate/problem/method hashes. Missing/unknown not zero. For lower-bound criterion L and valid interval [a,b]: PASS if a>=L, FAIL if b<L, otherwise UNKNOWN. Compare only same scope/method/scenario/fidelity. Examples: net/gross ratio, weighted reachable path lengths, area deviation, interface length, privacy scenarios, furniture footprint plus use clearance. 2D facade/opening proxy != annual daylight, energy, ventilation. Architectural quality/novelty requires qualified metrics and blind expert review. Independent check matrix derived from original confirmed P, not generator. Mandatory results exactly once; N/A requires proof.
- ROM: defects -> supported/unknown cause hypotheses -> typed permitted operators -> staged child -> fit/invariant checks -> same-P re-evaluation -> independently verified promotion or bounded search. R1 local edit; R2 spatial re-solve; R3 strategy change. Operators: MOVE_SPACE, RESIZE_SPACE, RESHAPE_SPACE, REALLOCATE_SPACE, REPACK_REGION, INSERT_CONNECTION, RELOCATE_OPENING, REBUILD_CIRCULATION, CHANGE_TOPOLOGY, CHANGE_STRATEGY, RESOLVE_CONSTRAINTS (no unauthorized relaxation), REBUILD_ELEMENTS. Priority may use estimated probability * expected gain / cost, only if estimates justified; otherwise deterministic rule order. Preserve incumbent; limited exploratory branches may remain invalid but cannot replace verified/accepted model. Stop on goal, cancellation, deadline, exhausted budget, no admissible action or declared stagnation. Never infer global infeasibility from repair failure.
- IS: typed Query/Command/Event/Transaction. Operation spec requires ID, exact input/output schema, authority, pre/postconditions, limits, failure codes, retry/idempotency, side effects, verification criteria. Shared refs carry schema, version, content hash. Pin original problem, rule/method/checker manifest, budget, approvals and model refs. Execution success != domain validity. One accepted terminal task attempt; atomically commit local result, event, refs, outbox and lease settlement. External operation is not an atomic database transaction: stage, execute, readback, reconcile unknown state before retry, independently verify and publish. Working/verified/accepted/published refs distinct. Source of truth is canonical data, derived views invalidated/rebuilt on change.
- IEM: mission state + finite iteration DAG, resource ledger, scoped capabilities, bounded feedback. H0 site/feasibility; H1 zoning/topology; H2 allocation; H3 geometry; H4 access; H5 elements. Co-design feedback may recompile/re-solve; each continuation is new admitted task. States distinguish input missing, unsupported, invalid, timeout/UNKNOWN, INFEASIBLE_IN_SCOPE, failure, partial, cancelled and accepted scoped result. A successful evaluator or solver call is not proof of valid design. Release requires bound pre-export and post-export evidence, destination state and required approvals.

## MFEB family index (150 design targets)
Each row is a proposed responsibility/mechanism and target symbol, **NOT** a verified API or a new physical package. Existing symbols are to be mapped before implementation. Family IDs are stable within this overlay. S01–S16 partition: S01 M01.01–05; S02 M01.06–11; S03 M02; S04 M03.01–03; S05 M03.04–09,.12; S06 M03.10–11; S07 M04.06–08,.10; S08 M04.01,.03–04,.09,.11,.15–20; S09 M04.02,.05,.12–14; S10 M05; S11 INF.01–03; S12 M06.01–13,.15; S13 M06.14,.16–24; S14 M08; S15 M07; S16 INF.04–15. LAB external.

### M01 — Perception and formulation (11)
Product owner(s): 04,05; shared types 01; UI 03.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M01.01 | Input intake | Bounded immutable input and provenance | `InputGateway.ingest` |
| M01.02 | CAD/BIM parsing | Expand supported entities and transforms; retain unsupported evidence | `DrawingParser.parse` |
| M01.03 | Text semantics | Typed extraction; source span and uncertainty | `BriefExtractor.extract` |
| M01.04 | Units and frames | Explicit source unit and invertible transformation | `InputNormalizer.normalize` |
| M01.05 | Element recognition | Geometry and semantic hypotheses; no silent promotion | `ElementRecognizer.detect` |
| M01.06 | Space program | Activities, quantities, space/relationship requirements | `ProgramBuilder.build` |
| M01.07 | Requirement classification | Separate mandatory/preferred/assumption and authority | `RequirementClassifier.classify` |
| M01.08 | Ambiguity and conflict | Tri-state applicability; explicit contradictory predicates | `BriefConflictDetector.detect` |
| M01.09 | Uncertainty | Assess missing inputs against intended scope | `UncertaintyManager.assess` |
| M01.10 | Formal problem | Immutable confirmed ProblemSpec and source hashes | `ProblemBuilder.build` |
| M01.11 | Input validation | Required facts, applicability, capabilities and authority | `InputValidator.validate` |

### M02 — Command and control (12)
Product owner(s): 06; broker 02.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M02.01 | Task decomposition | Typed tasks with inputs, outputs and prerequisites | `TaskCompiler.compile` |
| M02.02 | Dependencies | Finite per-iteration DAG; cycle rejection | `DependencyGraph.build` |
| M02.03 | Scheduling | Ready task selection subject to resource leases | `Scheduler.next_ready` |
| M02.04 | State machine | Persist guarded transitions and terminal outcomes | `StateMachine.transition` |
| M02.05 | Dispatch | Qualified capability plus authorization and lease | `Dispatcher.dispatch` |
| M02.06 | Decision policy | Use bound domain outcome; never override independent verdict | `WorkflowPolicy.decide` |
| M02.07 | Strategy choice | Select admissible M03 proposals within budget | `StrategyController.select` |
| M02.08 | Resources | Single authoritative ledger; atomic reservation/settlement | `BudgetAllocator.reserve` |
| M02.09 | Impact | Transitive dependency invalidation and recompute | `ImpactCoordinator.schedule` |
| M02.10 | Recovery | Typed failure; bounded retry/reconcile; resume pinned checkpoint | `RecoveryController.recover` |
| M02.11 | Human authority | Scope-specific exact-version approvals | `ApprovalController.request` |
| M02.12 | Termination | Budget, cancellation, stagnation, goal and no admissible work | `TerminationController.check` |

### M03 — Architectural cognition (12)
Product owner(s): 08; knowledge types 01.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M03.01 | Knowledge sources | Versioned source, edition, authority and provenance | `KnowledgeRepository.add` |
| M03.02 | Retrieval | Filter applicable sources then semantic/structural retrieval | `KnowledgeRetriever.retrieve` |
| M03.03 | Applicability | Tri-state typed predicates and exception evidence | `ApplicabilityChecker.check` |
| M03.04 | Symbolic reasoning | Traceable typed rule inference | `RuleReasoner.infer` |
| M03.05 | Spatial reasoning | Separate required, adjacency, access and visibility graphs | `SpatialReasoner.analyze` |
| M03.06 | Case reasoning | Adapt qualified analogues without changing mandatory semantics | `CaseReasoner.adapt` |
| M03.07 | Hypotheses | Propose intervention, expected effect and test | `HypothesisGenerator.propose` |
| M03.08 | Prediction | Bounded scoped heuristic or calibrated model | `EffectPredictor.predict` |
| M03.09 | Objective conflicts | Comparable objective vector; authorized tradeoffs only | `TradeoffAnalyzer.analyze` |
| M03.10 | Creative strategies | Bounded alternatives in topology, zoning, orientation, circulation | `StrategyGenerator.generate` |
| M03.11 | Compile strategy | Translate to typed solver directives; reject unsupported operations | `StrategyCompiler.compile` |
| M03.12 | Hypothesis effect | Matched parent/child comparison; confounders recorded | `HypothesisEvaluator.compare` |

### M04 — Hybrid solver (20)
Product owner(s): 08.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M04.01 | Problem decomposition | H0-H5 bounded master/subproblem decomposition | `ProblemDecomposer.decompose` |
| M04.02 | Site analysis | Allowed polygon minus exclusions; explicit frame | `SiteAnalyzer.analyze` |
| M04.03 | Feasibility | Necessary bounds and scoped proof; timeout distinct | `FeasibilityAnalyzer.analyze` |
| M04.04 | Zoning | Assign spaces to permissible zones | `ZoningEngine.generate` |
| M04.05 | Topology | Typed relation graph and alternative families | `TopologyGenerator.generate` |
| M04.06 | Variables | Finite grid or cell assignment variables | `VariableFactory.build` |
| M04.07 | Constraints | Trace each original requirement to encoding and independent check | `ConstraintCompiler.compile` |
| M04.08 | Objectives | Comparable soft costs; hard constraints never weighted away | `ObjectiveCompiler.compile` |
| M04.09 | Solver choice | Qualified backend and representation profile | `SolverSelector.select` |
| M04.10 | Propagation | Sound domain narrowing and necessary checks | `DomainPropagator.propagate` |
| M04.11 | Space allocation | CP-SAT rectangles or qualified connected-cell profile | `SpaceAllocationSolver.solve` |
| M04.12 | Geometry realization | Realize polygons; reserve walls; recalculate net area | `GeometryRealizer.realize` |
| M04.13 | Circulation | Reserve access capacity then verify free-space paths | `CirculationEngine.build` |
| M04.14 | Elements | Generate valid hosted walls, doors, windows within scope | `BuildingElementGenerator.generate` |
| M04.15 | Conflict analysis | Map proven conflict to scoped requirements and evidence | `ConflictAnalyzer.analyze` |
| M04.16 | Conflict learning | Valid scoped cuts only; heuristics do not exclude feasible solutions | `SearchConflictLearner.learn` |
| M04.17 | Search memory | Cache by problem, profile, assumptions, versions and seed | `SearchMemory.record` |
| M04.18 | Candidate pool | Immutable draft refs; deduplicate within declared symmetry | `CandidateRepository.add` |
| M04.19 | Multiobjective | Pareto comparison of comparable feasible candidates | `MultiObjectiveOptimizer.rank` |
| M04.20 | Diversity | Topology, geometry and strategy novelty; no invalid release | `DiversityArchive.retain` |

### M05 — Canonical building data (16)
Product owner(s): 01,05.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M05.01 | Contracts | Schema, semantic and reference validation; explicit migration | `ContractRegistry.validate` |
| M05.02 | Units | SI quantities; explicit source conversion and dimensions | `UnitSystem.convert` |
| M05.03 | Precision | Separate storage precision, solver grid and check tolerance | `PrecisionPolicy.quantize` |
| M05.04 | Coordinates | Invertible frame mapping, original frame and roundtrip | `CoordinateFrameRegistry.transform` |
| M05.05 | Identity and relations | Stable logical IDs and typed refs | `IdentityManager.resolve` |
| M05.06 | Semantics | Separate intended and realized attributes | `SemanticBuildingModel.validate` |
| M05.07 | Topology | Derive realized typed graph from actual geometry/elements | `TopologyModel.derive` |
| M05.08 | Geometry | Valid polygons, holes, boundaries and net/occupied area | `GeometryModel.validate` |
| M05.09 | Elements | Host relationships and explicit parameters | `BuildingElementModel.validate` |
| M05.10 | Consistency | Dependency closure, rebuild or invalidate derived views | `ConsistencyEngine.check` |
| M05.11 | State | Working, accepted and published references distinct | `BuildingStateStore.read` |
| M05.12 | Transaction | Stage, invariant check, compare-and-set, atomic local commit | `TransactionManager.commit` |
| M05.13 | Version | Immutable snapshot with parent, canonical digest and schema | `VersionManager.create` |
| M05.14 | Diff | Typed changes and geometric symmetric difference | `ModelDiffer.compare` |
| M05.15 | Restore and merge | New revision; conflict checks and revalidation | `RevisionManager.restore` |
| M05.16 | Provenance | Bind evidence to exact subject/method/context; hash not truth | `ProvenanceManager.attach` |

### M06 — Evaluation, critique and repair (24)
Product owner(s): 08 internal evaluator/critic/repair; 10 independent verification; 06 orchestration.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M06.01 | Contract checks | Validate schema, scope and bound references | `ContractChecker.check` |
| M06.02 | Geometry | Spatial index, intersection/containment and validity | `GeometryVerifier.verify` |
| M06.03 | Units | Dimensional consistency and independent scale witness | `UnitVerifier.verify` |
| M06.04 | Hard rules | Check original mandatory predicates independently | `HardRuleEvaluator.evaluate` |
| M06.05 | Access | Actual hosted portals and free-space connectivity | `AccessEvaluator.check_reachability` |
| M06.06 | Privacy | Scenario-specific permitted paths and visibility | `PrivacyEvaluator.measure` |
| M06.07 | Circulation | Path length, detour, bottleneck and clearance | `CirculationEvaluator.measure` |
| M06.08 | Efficiency | Net/gross area and functional deviations | `EfficiencyEvaluator.measure` |
| M06.09 | Furniture | Placement with use clearances and reachable access | `FurnitureEvaluator.fit` |
| M06.10 | Daylight | 2D proxy distinct from qualified illuminance simulation | `DaylightEvaluator.evaluate` |
| M06.11 | Environment | Require climate, model and qualified simulation for physical claims | `EnvironmentalEvaluator.simulate` |
| M06.12 | Buildability | Scoped element/host/constructability checks; professional limits | `BuildabilityEvaluator.check` |
| M06.13 | Regulations | Authoritative edition, jurisdiction, exceptions and applicability | `RegulationEvaluator.evaluate` |
| M06.14 | Architectural critique | Bound metric evidence and expert rubric; hypotheses not proofs | `ArchitecturalCritic.critique` |
| M06.15 | Multi-fidelity | Predeclared check cascade; proxy cannot replace required evidence | `EvaluationCascade.run` |
| M06.16 | Defect classification | Typed defect, severity, measured discrepancy, targets and evidence | `ViolationClassifier.classify` |
| M06.17 | Root cause | Dependency graph plus bounded matched interventions | `RootCauseAnalyzer.diagnose` |
| M06.18 | Repair generation | Typed action, parent, target, parameters, preconditions, scope | `RepairPlanner.propose` |
| M06.19 | Repair level | Local R1, structural R2, strategic R3 | `RepairLevelSelector.select` |
| M06.20 | Transactional execution | Admitted task; child proposal and fit checks before commit | `RepairExecutor.apply` |
| M06.21 | Re-evaluation | Bind child report; check every required predicate before approval | `ReEvaluator.compare` |
| M06.22 | Convergence | Bound attempts, branches, depth, time and repeated states | `ConvergenceMonitor.check` |
| M06.23 | Acceptance | 08 ranking distinct from 10 verdict; release gate binds evidence and authorization | `DecisionGate.decide` |
| M06.24 | Human review | Exact version/scope and professional authority; no waiver of binding rules | `HumanReviewGateway.request` |

### M07 — Engineering integration (12)
Product owner(s): 08 exporters; 02 execution; 03 UI; 10 artifact checks.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M07.01 | Element mapping | Stable source IDs and target capability/loss matrix | `ElementMapper.map` |
| M07.02 | Geometry conversion | Explicit units, frames, curve approximation and bounds | `GeometryConverter.convert` |
| M07.03 | DXF/DWG | Staged new-file export and actual readback | `CADExporter.export` |
| M07.04 | IFC/BIM | Qualified semantic and placement mapping; IDS not full validation | `BIMExporter.export` |
| M07.05 | AutoCAD | Approved operation and exact destination; no arbitrary commands | `AutoCADAdapter.execute` |
| M07.06 | Revit | Qualified API context/transaction; exact approved operation | `RevitAdapter.execute` |
| M07.07 | Studio | Render canonical version and evidence; typed commands | `StudioGateway.publish` |
| M07.08 | Readback | Inspect actual persisted destination state | `ReadbackEngine.read` |
| M07.09 | Roundtrip | Compare required geometry, semantics, units and losses | `RoundtripVerifier.compare` |
| M07.10 | External changes | Detect changes against known source/destination refs | `ExternalChangeDetector.detect` |
| M07.11 | Synchronization | Propose ChangeSet; resolve conflicts and reverify | `SynchronizationEngine.propose` |
| M07.12 | Documentation | Version-bound engineering documents and scope limitations | `DocumentationBuilder.build` |

### M08 — Experience and learning (14)
Product owner(s): 07; mission context 06.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| M08.01 | Working memory | Read mission context and pinned refs | `WorkingMemory.snapshot` |
| M08.02 | Experience | Qualified problem/action/result/cost/version record | `ExperienceRepository.append` |
| M08.03 | Success examples | Index independently checked cases within scope | `SuccessfulCaseIndex.add` |
| M08.04 | Failures | Separate invalid design, tool error, proof and budget limit | `FailureMemory.classify` |
| M08.05 | Similarity | Versioned numeric/structural features and bounded retrieval | `SimilaritySearch.find` |
| M08.06 | Strategy learning | Smoothed conditional estimates; compare fixed baseline | `StrategyLearner.fit` |
| M08.07 | Solver learning | Rank only qualified compatible backends | `SolverPolicyLearner.fit` |
| M08.08 | Parameter tuning | Development/validation only; matched budget | `ParameterTuner.optimize` |
| M08.09 | Repair learning | Estimate effect, success and cost from qualified attempts | `RepairPolicyLearner.rank` |
| M08.10 | Ranking | Comparable metrics and reviewed preference pairs | `DesignRanker.fit` |
| M08.11 | Preferences | Authorized soft preferences only | `PreferenceLearner.update` |
| M08.12 | Dataset | Provenance, group splits, duplication and leakage controls | `DatasetBuilder.build` |
| M08.13 | Policy evaluation | Independent predeclared comparison; no final-holdout tuning | `PolicyEvaluator.compare` |
| M08.14 | Promotion and rollback | Explicit authorized version pointer; running missions pinned | `PolicyRegistry.promote` |

### INF — Infrastructure (15)
Product owner(s): 01,02,06.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| INF.01 | Tool registry | Versioned capability, rights, protocol, qualification and resources | `ToolRegistry.resolve` |
| INF.02 | Agent runtime | Bounded typed provider call; output untrusted until validated | `AgentRuntime.execute` |
| INF.03 | LLM adapters | Local default; schema, context, resource limits; no direct writes | `LLMAdapter.invoke` |
| INF.04 | Worker isolation | Least privilege file/network/process boundaries; fail closed | `WorkerSupervisor.launch` |
| INF.05 | Resources | Authoritative broker lease; capacity distinct from cumulative use | `ResourceGovernor.acquire` |
| INF.06 | Security | Authorize exact operation and destination at side effect | `AuthorizationEngine.authorize` |
| INF.07 | Network | Default deny unless explicitly authorized | `NetworkPolicy.enforce` |
| INF.08 | Health | Capability probes distinct from product qualification | `HealthMonitor.probe` |
| INF.09 | Failures | Retryable typed failures, bounded recovery and reconciliation | `FailureHandler.handle` |
| INF.10 | Events | Correlated immutable journal, idempotent delivery | `EventJournal.append` |
| INF.11 | Metrics | Measured wall/CPU/GPU/RAM and actual usage | `TelemetryCollector.measure` |
| INF.12 | Config | Typed pinned config and migration | `ConfigManager.resolve` |
| INF.13 | Dependencies | Pinned compatible versions, license and availability | `DependencyValidator.check` |
| INF.14 | Backup and restore | Consistent checkpoint and integrity verification | `BackupRecovery.restore` |
| INF.15 | Evidence | Immutable refs, hashes, scope and redaction | `ExecutionEvidence.capture` |

### LAB — Independent laboratory (14)
Product owner(s): 07 with isolated evaluation boundary.

| MFEB ID | Family | L3 mechanism | L4 target symbol |
|---|---|---|---|
| LAB.01 | Problem bank | Versioned cases with feasibility evidence and scope | `ProblemBank.register` |
| LAB.02 | Generator | Seeded parameterized cases and validated witnesses | `ProblemGenerator.generate` |
| LAB.03 | Holdout | Protected cases and independent check matrix | `HoldoutManager.issue` |
| LAB.04 | Fault injection | Controlled mutations and known defect labels | `FaultInjector.inject` |
| LAB.05 | Independent evaluation | Original semantics and actual output; no generator PASS trust | `IndependentEvaluator.evaluate` |
| LAB.06 | Regression | Matched version and case comparison | `RegressionRunner.compare` |
| LAB.07 | Ablation | A/B/C real configurations, equal budget | `AblationRunner.run` |
| LAB.08 | Generalization | Grouped unseen families and explicit scope | `GeneralizationEvaluator.run` |
| LAB.09 | Statistics | Paired effects, uncertainty and error rates | `StatisticalAnalyzer.compare` |
| LAB.10 | Resources | Measure time, memory, GPU and dependency usage | `ResourceProfiler.measure` |
| LAB.11 | Blind review | Randomized anonymous designs, rubric and disagreement | `BlindReviewEngine.prepare` |
| LAB.12 | Evidence protection | Sealed manifest and separated access | `EvidenceVault.seal` |
| LAB.13 | Official run | Frozen manifest; one official run/day policy as reported; no hidden answers | `OfficialRunController.execute` |
| LAB.14 | Progress | Report regressions by class; no post-hoc metric replacement | `ProgressAnalyzer.compare` |

## Required executable contracts (target, not public API change)
- Confirmed ProblemSpec: id/revision, site, frame, source refs, activity/program, required and preferred rules, uncertainties, authorized scope and hash.
- RequirementSpec: id, source/authority, severity, typed applicability/predicate, dimension, verification method and version. Binding rules cannot be waived by optimizer/user. Unknown applicability for a required check blocks release.
- PlanRef: logical plan ID, immutable version ID, content hash, schema version. Internal SI metres, area m²; preserve original unit provenance; finite geometry.
- SolverResult: execution and solver status, encoding/profile/scope hash, grid, assumptions, feasible assignment or scoped proof, elapsed resources. UNKNOWN != infeasible.
- EvaluationReport: exact plan/problem/requirements/policy/method/checker hashes, execution status, one result per check ID, measurements, evidence, scope. PASS/FAIL/BLOCKED/NOT_APPLICABLE (reasoned); UNKNOWN and NOT_EVALUATED are blocked conditions. Internal ranking report and independent verification report distinct types.
- RepairAction: operator, base ref, typed parameters, affected IDs, preconditions, allowed scope, predicted impact, budget. Recheck closure from registry/impact graph, not proposer-controlled list.
- TaskRequest: task/mission/attempt IDs, capability, exact input refs, expected subject, budget, deadline, idempotency, manifest. Result: execution status, domain status, payload/error/evidence and resource usage. Broker rejects stale/duplicate/unbound results.
- Decision/Approval/Release: exact subject, requirements, report/manifest hashes, checked scope, decision, authority, destination/operation, expiry where applicable. Design selection is not CAD write permission. External write requires current authorization at side effect and target reconciliation.
- ExperienceRecord and PolicyCandidate: provenance, dataset groups, pinned version, measured outcome, cost and evaluation protocol. Never train on protected holdout results.

## Evidence snapshot and unresolved implementation
Observed GitHub main: d3dec60599a558304c089347352204d129c878fd. Main includes bounded PlanBrief/BuildingPlan, three topology-family CP-SAT solver, independent geometry/DXF checks and Studio. See docs/PROJECT_STATE.md and src/building_ai/{building_model,design,verification}. Main tree does not contain general agents/providers/learning packages in the observed snapshot. This is not an assertion about the local working tree.
- PRs #31/#32 merged; #36 site flow open; #38 CAD draft; #40 DXF security draft; #43–45 dependent research engine drafts; #46 V8.4 registry draft. No merge/qualification implied.
- Reported official benchmark 2026-11-29 (conversation report, raw evidence not independently accessed): A 8/25, B unavailable, C 5/25; C produced 9 independently valid candidates in three cases but accepted none; 10/11 injected defects detected, unit defect missed; zero independently proven repairs. Treat these as reported results only, not new tests.
- First build slice: reconcile actual Coordinator/Critic/Verifier contracts to independent verdicts, eliminate false rejection of valid candidates, catch unit defects, demonstrate bounded V1->V2 repair and make B runnable. Reuse existing components. No second official run that day; development tests distinct. Then qualify expanded representations, cognition/quality, learning and CAD/BIM scope incrementally. INF/security and independent testing accompany each slice.
- No verified complete source mapping for the 150 families. Every family starts NOT_AUDITED / UNVERIFIED until exact code, tests and evidence mapped. No fake PASS or completeness percentages.

## Remaining design decisions and exit gates
L0-L2: agreed design structure/flows. L3: principal mathematical/algorithm design established; complete representation-specific formulas, applicability, tolerances and independent check methods per slice. L4: principal class/port signatures defined; complete machine-readable types, enum mappings, pre/postconditions, failure semantics, parameter domains and compatibility per slice. L5/L6: not completed or accepted. Freeze the architecture, not unsupported scientific claims.
Before implementing each slice: source-path ownership/traceability; reuse vs change decision; typed executable contract; test fixtures, negative cases and acceptance scope; predeclared limits and resource budget; review approval. No new global redesign.
Before any H:/alie or Git integration: separate authorized reconciliation of local HEAD, worktree, branches, staged/untracked changes, actual benchmark evidence and GitHub refs; preserve both histories; no destructive merge, force-push or reset.
