# ADR 005 — One shared Coordinator and replaceable specialized tools

Version 2; 2026-11-16; proposed target decision explicitly requested by ARCH-TREE-01. Runtime is PLANNED, not an implemented capability.

Decision: one Studio conversation and shared Coordinator in 06, independent of building assumptions. Dynamic specialist tools/providers implement bounded interfaces. Building semantics live in 04/05/08/09; deterministic calculations and independent 10 checks remain separate from AI decisions. Switching Revit/AutoCAD/ETABS/SAFE changes the active tool/context, not the brain or canonical project.

Why / alternatives: separate per-application chats/coordinators would fork history, versions, consent and evidence; a building-specific generic core would prevent non-building validation. Reuse trusted existing tooling/configuration/thin adapters before inventing another runtime. The existing Council concept and proposed Coordinator refer to one runtime, not two engines.

Consequences: define task/result/artifact references and capability/budget/permission boundaries before real external actions. Validate generic runtime on a non-building fixture. A future authorized Windows bridge in 02 handles transport/consent; domain adapters retain module ownership. No actual provider, paid call or installed-software control is established here.

Evidence: [01 agent/task contracts](../agent-job-contract.md), [existing runtime roadmap P06-1/2](../MASTER_ROADMAP.md), [#26 single-chat proposal](https://github.com/alirezamizbani/building-ai-studio/blob/e371d2a11753bbfb89303bc75648783c8c098273/docs/PRODUCT_VISION_INTEGRATION_FIRST.md), [target/layer boundaries](../SYSTEM_ARCHITECTURE.md). #25's deterministic assistant and optional provider routing are not proof of the generic runtime.

Revision 2 — final review: essential #26 requirements are now normative in the [existing official roadmap](../MASTER_ROADMAP.md#چشمانداز-نهایی-محصول--الزام-هدف-نه-قابلیت-موجود), rather than reachable only through an unmerged proposal. The Dock targets Revit 2024, AutoCAD, ETABS and SAFE; switching tools preserves conversation/project context. Authorized real control must be visible in the destination, independently read back and tested with explicit Preview/Approve/Write/Read-back/Undo limits. No connection, paid API, runtime or bridge is implemented by this documentation revision.
