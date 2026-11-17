# Project state — operational index

Snapshot: **2026-11-17 UTC / ARCH-01**. Recheck GitHub, not old conversation or
pre-merge snapshots. Single mission ledger: [MASTER_ROADMAP](MASTER_ROADMAP.md).
Ownership: [SYSTEM_ARCHITECTURE](SYSTEM_ARCHITECTURE.md) and [boundaries](architecture-boundaries.md).

## Actual main and acceptance

Main **d3dec60599a558304c089347352204d129c878fd** contains #29/#30/#31/#32.
[Latest observed Foundation43939808798](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43939808798)
succeeded on that SHA. [Full main Linux43921366545](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921366545):
**598 passed / zero skips**, Ruff/two Schema catalogs/17 models; [Windows43921361875](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921361875):
**66 selected / zero skips** (9 native,19 API,38 model); [main Studio43921371434](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43921371434)
and real Chrome/download/readback passed. Selected cases overlap the full suite;
baseline Foundation optional skips are not full planner acceptance.
[Completed merge/current-main record](https://github.com/alirezamizbani/building-ai-studio/pull/32)
supersedes the explicitly pre-merge [checkpoint](studio-merge.md).

IN_MAIN, partial modules:01 public contracts/units/identity;02 DXF/plan loopback jobs
and Linux/Windows confinement;03 DXF UI and opt-in plan Studio;04 bounded DXF checks;
05 bounded canonical model/history;08 finite deterministic plan families/SVG/DXF;
10 independent geometry/access/CAD readback. Known10×8 produces3 options and actual
sample version/Diff/automatic engine Undo. Interactive edit/Undo **DEFERRED**.
Quality **NEEDS_DESIGN_REVIEW**; north/windows/daylight/furniture/codes **UNVERIFIED**.
Personal Windows10/11 laptop **NOT_TESTED**. Native Windows Job Objects are not a
Revit/AutoCAD/ETABS/SAFE connector or runtime06.

## Open proposals — unchanged by ARCH-01

| PR | Branch / head | Meaning |
|---|---|---|
| [#12](https://github.com/alirezamizbani/building-ai-studio/pull/12) | governance/product-tree-mission-gate / c3502534 | old governance proposal, not active policy |
| [#25](https://github.com/alirezamizbani/building-ai-studio/pull/25) | wp03-03-mvp-drawing-assistant / e2c3ba43 | independent assistant/packaging proposal, user acceptance unresolved |
| [#26](https://github.com/alirezamizbani/building-ai-studio/pull/26) | docs/ten-part-connection-first-roadmap-2026-11-13 / e371d2a1 | draft vision; official requirements live in existing roadmap |
| [#27](https://github.com/alirezamizbani/building-ai-studio/pull/27) | spike/hywe-headless-bridge /2954647a | connection PASS, geometry LIMITED; research |
| [#28](https://github.com/alirezamizbani/building-ai-studio/pull/28) | spike/hywe-plan-geometry /ab6b48c9; base #27 | tested native plan engine UNSUITABLE; retained evidence |
| [#33](https://github.com/alirezamizbani/building-ai-studio/pull/33) | docs/site-to-building-brief-first /2f047839 | PROPOSED site/requirements/parking/BIM; not merged/fully adopted |
| [#34](https://github.com/alirezamizbani/building-ai-studio/pull/34) | agents/human-experience-01 /0511f0db | proposed human-experience/team-coordination TOMLs; no activation proof |

New [ARCH-01 PR #35](https://github.com/alirezamizbani/building-ai-studio/pull/35) is documentation only and IN_REVIEW;
its [report](architecture/ARCH-01.md) records the exact test/role evidence. No PR
may be automatically merged; overlap with #33/#34 is for owner review, not copying.

## Effective knowledge and current scope

Architecture is the present product focus: real site drawing, staged needs/Brief,
architectural options/revisions and real CAD. Current MVP is not this full workflow.
Multi-storey/units/parking/ramp/elevator/stair/3D/facade/Revit2024 remain future.
Structural/electrical/MEP work is preserved but not heavy current development.
One model05, generic06, specialized08 and independent10: [ADRs](decisions/001-modular-monolith.md).
OR-Tools/Shapely is the accepted bounded engine, not general design quality;
HYWE's successful bridge does not fix its tested geometry defects. No engine change
is authorized. Ready-code preference, separate code/model/data/dependency licenses
and owner decisions follow [AGENTS](../AGENTS.md).

Active **ARCH-01** changes only product/development knowledge and role handoffs.
The [nine-role team](CODEX_TEAM.md) uses existing Codex generic Subagent capability
with explicit shared instructions; native custom-role discovery/dispatch is
NOT_TESTED. No runtime06 or product capability is built. Real role invocation and
remaining limits are in the [report](architecture/ARCH-01.md).

**NEEDS_DECISION:** exact identifiers/source of earlier QUALITY-FIRST missions were
not found in main/branches or Issues/PR title search. Owner reference requested;
no answer inferred from a request to continue. Preserve all previous IDs/statuses;
only their definitive mapping is stopped. No old mission is deleted or marked DONE
because of this gap. The [roadmap mapping](MASTER_ROADMAP.md) distinguishes verified
history from this unresolved source. Other issues: #25 acceptance, proposal overlap,
license review before adopting AGPL/model/data, general architectural rules and
licensed app environments. None justifies unsolicited implementation.

## Exact restart procedure for the next mission

Read AGENTS → this index → roadmap → architecture/ADRs → selected team role; verify
live main/PR/CI and source/patch hashes. Identify module owner and explicit mission.
For this mission, finish review PR/evidence then stop; no engine/UI/research product
implementation, third repository or next mission is authorized. Major decisions:
options/trade-offs/risks/recommendation, at most one essential question; recorded
answers are reused, vital unanswered choices stop dependent work at NEEDS_DECISION.
