# ADR006 — Architecture focus and bounded Codex development roles

Version1;2026-11-17; ARCH-01, owner-requested scope, proposed for PR review.

Decision: keep one Building AI Studio/ten-module modular monolith, with current
architecture focus: site CAD → staged requirements/Brief → real options → reviewed
revisions → CAD readback. Preserve multi-storey/parking/core/3D/facade/Revit2024
future gates and structural/electrical/MEP targets without starting heavy work.
05 remains canonical,06 generic,08 specialist design,10 independent verification.
The ten historical README definitions and public1.0.0 remain unchanged.

Codex's Researcher/Designer/Reviewer are development roles, not runtime06. Start
with minimum needed roles and independent handoffs; others activate on demand.
Reuse existing AGENTS, roadmap, ADRs and host Subagent tools. Native custom-role
loading/Cloud dispatch has not been proved: use explicit shared instructions and
report that limit. No invented profile configuration or new runtime is needed.

Alternatives: auto-enable all nine agents (unnecessary cost/authority confusion),
ship speculative native TOMLs (diagnostics accepted missing/bad files, not proof),
build a scheduler/second model/product (duplicates accepted infrastructure), or use
shared instructions with actual generic Subagent evidence (selected fallback).
PR #34's separate role proposal remains unmerged pending review/reconciliation.

Consequences: real generic delegation can be PASS while custom-role dispatch is
NOT_TESTED; read-only role instructions are not a separate OS-enforced sandbox.
Parent controls scope/owner contact/integration. Major decisions require owner
approval with options/risks/recommendation, one question at a time. Minor reversible
choices within scope proceed. Unanswered vital decisions remain NEEDS_DECISION.
REUSE → CONFIGURE → THIN ADAPTER → EXTEND → CUSTOM BUILD; separate code/weights/
data/dependency licenses. No main-engine selection, cost or schema migration here.

Evidence: [owner rules](../../AGENTS.md), [single roadmap](../MASTER_ROADMAP.md),
[team/handoff](../CODEX_TEAM.md), [actual capability/review evidence](../architecture/ARCH-01.md),
[merged bounded product/main acceptance](https://github.com/alirezamizbani/building-ai-studio/pull/32),
[#33 proposed scenario](https://github.com/alirezamizbani/building-ai-studio/pull/33),
[#34 proposed agents](https://github.com/alirezamizbani/building-ai-studio/pull/34).
No old QUALITY-FIRST mission is removed/reclassified without its source and an
explicit decision; unknown identifiers remain an open mapping, not invented IDs.
