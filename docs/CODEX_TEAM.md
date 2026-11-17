# Codex development team — ARCH-01

Development roles serve the primary Codex and product owner. They are not product
modules, deployed AI agents or nine simultaneous workers. [AGENTS](../AGENTS.md),
the [single roadmap](MASTER_ROADMAP.md) and [module boundaries](architecture-boundaries.md)
apply to every role. Model05 is authoritative;06 remains generic;08 designs;10 verifies.

## Roles

| Stable role | Priority / inputs | Deliverable and authority boundary |
|---|---|---|
| Architecture Researcher / `architecture_researcher` | Initial1; accepted Brief, existing code/ports/research, explicit quality gap | Reuse comparison: exact version/commit, real execution evidence, separate code/weights/data/dependency licenses, gap and smallest adapter. Read-only; cannot select the main engine or adopt a license |
| Architectural Designer / `architectural_designer` | Initial2, after accepted requirements/research; model05 interfaces and constraints | Bounded design-method/implementation proposal, owned paths, model-derived outputs and negative cases. Writes only within assigned mission; no invented geometry/area, duplicated model, guessed regulations or independent self-certification. ARCH-01 permits documents only |
| Independent Reviewer / `independent_reviewer` | Initial3; immutable source, actual model/files, Brief and acceptance gates | Independent findings/recomputation, severity/location/reproduction and PASS/FAIL/UNVERIFIED/NOT_TESTED per gate. Read-only; cannot waive requirements, merge or certify engineering from CI |
| Building Requirements / `building_requirements` | On demand; site drawing provenance/units/coordinates, user answers/program | Versioned Brief proposal separating confirmed/unknown data, hard constraints/preferences and next necessary unanswered question. No invented local rule or repeated question. Product interview differs from development-owner approval |
| CAD/BIM Engineer / `cad_bim_engineer` | On demand; model05, exact format/SDK versions, authorized fixtures | Unit/identity/format mapping and actual export/readback;2D/3D/facade derive from05. DWG and Revit2024 support require proof; no installed-app write without authorization |
| Structural Interface / `structural_interface` | On demand; architectural geometry and supplied structural assumptions | Initial coordination constraints for grid/core/columns/openings/risers and unknowns. No member/seismic design or engineering approval; heavy structural/electrical/MEP work remains future |
| Learning Researcher / `learning_researcher` | On demand; licensed versioned fixtures, quality criteria and feedback | Benchmark/ground-truth/baseline proposal with provenance and repeatability. No automatic training, private-data upload, model-weight download or promotion |
| System Auditor / `system_auditor` | On demand; paths/imports/contracts, licenses, cost/security/process evidence | Sourced boundary/license/cost/security audit and smallest reversible correction. No new infrastructure, public1.0.0 migration, paid service or unknown laptop program without required decision |
| Decision Steward / `decision_steward` | On demand; existing ADRs/owner decisions and specialist evidence | Up to3 options with benefits/drawbacks/risks and recommendation; at most one essential unanswered decision question. Tracks decisions, does not make them for the owner |

## Activation and handoff

Primary Codex selects the minimum necessary role. Default: one active specialist;
Researcher → Designer → independent Reviewer is a sequence, not permission to start
product development. Six other roles stay lightweight and usable by passing their
row plus this contract to the specialist. No new scheduler, runtime06, model API,
agent database or persistent infrastructure is introduced. The primary Codex is the
owner-facing orchestrator and integration authority. Children cannot independently
spawn a team. Concurrent work requires independent tasks/non-overlapping writes and
parent coordination; a read-only review cannot become implementation.

Use this contract in the task and returned report:

```text
MISSION_ID / ROLE / SOURCE_REF (immutable SHA; for local/untracked inputs also file SHA256 or retained patch/snapshot hash)
OBJECTIVE / INPUTS (Brief/files/previous decisions/evidence)
OWNED_PATHS / READ_ONLY_PATHS / FORBIDDEN_ACTIONS
ACCEPTANCE_CRITERIA / RESOURCE_AND_NETWORK_BUDGET
APPROVED_DECISIONS / OPEN_DECISIONS
FINDINGS (severity, location, reproduction; fact vs recommendation)
ARTIFACT_PATHS / COMMANDS_AND_ACTUAL_RESULTS
STATUS: TASK_COMPLETE | PARTIAL | BLOCKED | NOT_TESTED | NEEDS_DECISION
NEXT_OWNER / NEXT_PERMITTED_ACTION
```

TASK_COMPLETE means the specialist task finished, never roadmap DONE, product
approval or merge permission. Only actual execution establishes a test result.
Designer output does not replace independent file/model inspection. The reviewer
of a deliverable must be distinct from its producer; changing the same agent's
role label is not independent review. If separation is unavailable, independent
acceptance remains NOT_TESTED. Recheck affected evidence whenever reviewed inputs
change; retain their exact file/patch hashes. A vital
unanswered owner decision is NEEDS_DECISION: stop dependent work at that boundary;
continue only already-authorized independent work. Do not repeat recorded answers.

## Capability checked and honest fallback

Installed CLI: **codex-cli0.167.0-alpha.4**; `codex features list` reports multi_agent
stable/enabled. No-model diagnostics `features list` and
`app-server --strict-config --print-startup-config` accept role config paths but
also accept missing role files and malformed role TOML. Invalid root sandbox_mode
is rejected. Therefore diagnostic exit0 does not prove loading/dispatch of a role.
Upstream schema is background evidence, not a version match or runtime proof.

Current Cloud spawn accepts task_name/message/fork_turns, without a custom role/type
binding. Naming a task independent_reviewer does not prove `.codex/agents` discovery.
**Chosen fallback:** AGENTS plus this shared catalog; explicitly supply the selected
role and contract to an available Subagent. No speculative `.codex/agents/*.toml`,
native config, hidden global setting, model override or permission change is shipped.
PR #34's two TOML proposals stay unmerged and are not evidence of activation.

Actual platform Subagent invocation is tested separately in [ARCH-01 evidence](architecture/ARCH-01.md).
Native custom-role discovery and Cloud profile dispatch remain **NOT_TESTED**.
If spawning is unavailable, report NOT_TESTED and its blocker; do not simulate a
spawned agent. Shared instructions remain usable in an authorized parent task.
