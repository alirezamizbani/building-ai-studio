# ARCH-01 — product north star and Codex development team

2026-11-17; branch `architecture/arch-01` from live main
**d3dec60599a558304c089347352204d129c878fd**. Documentation/instruction changes only;
no product code/configuration/dependency/workflow/public contract changes or merge.
This report links the [single roadmap](../MASTER_ROADMAP.md), not a new roadmap.

## Live baseline and proposals inspected

Main includes merged #29/#30/#31/#32. [Latest observed Foundation43939808798](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43939808798)
passed on that SHA; [full main Linux43921366545](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921366545)
passed598/zero skips and [Windows43921361875](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921361875)
passed66 selected/zero skips with actual Job Objects/Chrome/DXF. These are baseline
facts, not new execution results for this documentation branch. Current branch
checks are recorded below/at its review PR after they execute.

Live open heads at recovery: #12 c3502534, #25 e2c3ba43, #26 e371d2a1,
#27 2954647a, #28 ab6b48c9 (base #27), #33 2f047839, #34 0511f0db.
#33's AGENTS change and complete proposed site-to-building/parking/BIM document were
read; no merge or full adoption. Its useful areas match the owner's explicit
ARCH-01 brief and are mapped into the existing official north star, not copied as
a competing brief/roadmap. Candidate tools in #33 remain research proposals, not
adopted dependencies. #34's two TOML roles/AGENTS changes were read as overlapping
unmerged proposals; not installed, copied, modified or used as activation proof.

Contradictions corrected: current-state documents still placed #29/#31/#32 in PR
snapshots and listed fa6217a or64d43b5 as latest main. Live merged main/CI is now the
current index and AS_IS; older evidence remains dated history. PRODUCT-WINDOWS-01
and STUDIO-MERGE-01 DONE follow already-observed merges and exact-main acceptance,
not a new acceptance claim. No unknown QUALITY-FIRST ID/status is changed.

## North star and scope preservation

One product, architecture current focus, staged site requirements/Brief/design/
review/revision/CAD; future multi-floor/units/parking/ramp/core/3D/facade/Revit2024.
05 only source,06 generic,08 designs,10 independent. Existing ten numbered README
definitions are checked byte-for-byte against baseline. Structural/electrical/MEP
future targets are retained. Current six-space10×8 solver/form is not already the
new site-to-building workflow. NEEDS_DESIGN_REVIEW, UNVERIFIED and interactive Undo
DEFERRED stay explicit. No product feature, UI, engine or new infrastructure built.

## Reuse and decision audit

Reused AGENTS/README/roadmap/state/architecture/ADRs and existing host collaboration.
New documents fill only missing shared role/handoff and capability-evidence gaps;
no custom execution code is necessary. No third-party code/model weights/data or
new dependency adopted. Code, weights, data and dependencies require independent
license checks in future research. ADR006 records alternatives and consequences.
Owner consultation and five-stage reuse policy are in AGENTS; one essential question
maximum, no repeat of recorded decisions, no unapproved scope expansion.

QUALITY-FIRST: case-insensitive main text search and live branch listing found no
identified mission under that name; GitHub search for the exact title with is:issue
and is:pull-request both returned0 results. This is not proof that no earlier
conversation mission exists. Owner source/IDs requested once; a request to continue
is not an answer. Definitive mapping remains NEEDS_DECISION and stopped at that
boundary; verified old mission IDs/statuses and future scopes remain intact. The
roadmap maps existing quality/research/model/benchmark work without inventing
ARCH-02…08 or declaring unidentified old work DONE.

## Codex capability probes — no model invocation

Installed binary `codex --version`: **codex-cli0.167.0-alpha.4**.
`codex features list`: multi_agent stable true; multi_agent_v2 stable false.
A readonly-PATH alias warning was observed; version and diagnostic commands ran.
No login/config secrets or raw startup configuration are committed.

| Probe | Actual outcome | What it proves |
|---|---|---|
| Role config registration through features list | exit0 | Diagnostic accepts metadata; not role execution |
| Same config_file points to missing file | exit0 | No file-load proof |
| Role file contains malformed TOML | exit0 | Diagnostic cannot validate role payload/activation |
| Invalid root sandbox_mode | exit1, expected enum error | Bootstrap parser active; accepted enum read-only/workspace-write/danger-full-access |
| app-server --strict-config --print-startup-config with valid/malformed role payload | exit0; no server left running | Startup diagnostic success is not full role validation |
| Host spawn tool schema | task_name/message/fork_turns, no custom role/type selector | Explicit-role generic fallback available; no native profile-binding proof |

[Upstream config schema](https://github.com/openai/codex/blob/b8cbdbfeff72869e5d715480572aad24f739aa65/codex-rs/core/config.schema.json)
was read for context, not treated as this installed alpha's matching schema.
No `.codex/config.toml` or `.codex/agents/*.toml` is shipped: native custom loading
and Cloud profile dispatch **NOT_TESTED**. Configuration format gate is N/A because
no native settings are introduced, rather than false PASS from exit0. Shared
AGENTS/[team catalog](../CODEX_TEAM.md) is the explicitly allowed fallback.

## Actual independent Subagent test

Parent used the real collaboration.spawn_agent tool once, task
`/root/arch01_independent_reviewer`, fork_turns **none**. It received a bounded
Independent Reviewer role, source SHA/working-tree state, explicit shared catalog,
read-only scope/no writes/no model/API invocation/no child spawn, acceptance and
handoff fields. It actually read AGENTS/team/README/architecture/ADRs, reported
commands and returned independent findings. No inherited conversation history was
requested. Same shared filesystem and inherited tool availability remain: the
read-only boundary is task policy, not a separately proved OS sandbox.

Findings: MEDIUM missing exact hash for local/untracked review inputs; LOW explicit
producer/reviewer separation; LOW consistent EXTEND stage. Parent corrected the
contract with file/patch hashes, distinct reviewer and re-review after input change,
and aligned reuse wording. This is **PASS for actual generic Subagent invocation**,
not auto-loading `.codex/agents` or product runtime06. Native dispatch NOT_TESTED.
A second turn of the same real Subagent rechecked only the corrections with
sha256sum/targeted rg, both exit0. All three corrections PASS. Frozen review inputs:

```text
7d733039fb1f1bbea40e0cb6e4cb7df6523ef478c09341708a17db8338fff780 AGENTS.md
25191a3b1c87e31c73b600232d06a76c4ed27e0eb85cba33886cdbfe31bb148f docs/CODEX_TEAM.md
67de91185de94be82ed20a424f5e8f0e9b7992c50a0d48f46f5b7ba545f70f8d docs/SYSTEM_ARCHITECTURE.md
```

The specialist independently verified these exact hashes. Other document edits
were integrated by the parent; no claim of independent review of all later edits.
One specialist session/two bounded turns; other eight roles were not launched.

## Acceptance and stop

Role/authority/handoff definitions: nine roles, initial three prioritized, six
on-demand. Real generic invocation executed; native custom registration/dispatch
NOT_TESTED with specific limitation. Owner rules/reuse/quality-source boundary are
explicit. Runtime code/schema/import/dependency/workflows must be unchanged.
Actual local full plan-extra pytest: **598 passed in39.81s, zero skips** using the
existing Python3.12 environment with current src first on PYTHONPATH; no dependency
installation/change. Ruff passed; Schema verified two catalogs/17 models. Historical
README definitions exactly match all10 baseline lines. git diff --check and local
Markdown file/anchor checks passed (155 links before final report-link additions).
Product paths src/gateway/frontend/tests/schemas/pyproject/uv.lock/workflows/fixtures/
tools have zero diff against baseline. No native settings were added (format N/A),
all documents/evidence must parse/link correctly; no unrun CI is called PASS. Deliver one separate PR,
do not merge it or #33/#34/other proposals, then stop. No next mission authorized.


[Machine-readable local evidence](ARCH-01-evidence.json) records exact review-input
hashes and separates actual generic execution from unproved native activation.
JSON parses with Python's stdlib. It is an evidence file, not a Codex configuration.


## Review delivery

[Separate PR #35](https://github.com/alirezamizbani/building-ai-studio/pull/35), base
main, branch architecture/arch-01, remains **IN_REVIEW, not merged**. Current-head
[Actions checks](https://github.com/alirezamizbani/building-ai-studio/pull/35/checks)
and its final PR delivery record distinguish CI results from the local checks
above. Native custom dispatch remains NOT_TESTED and exact prior QUALITY-FIRST
mapping remains NEEDS_DECISION; neither limit is hidden by a green software test.
No further mission/product implementation is authorized after this delivery.
