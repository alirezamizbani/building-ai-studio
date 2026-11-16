# ADR 004 — HYWE is optional research, not the native plan engine

Version 1; 2026-11-16; proposed architectural ratification of SPIKE-HYWE-01/02 evidence. Applies to upstream e7f394c50c3e924cd7d879ab2f0121c45bc03dd0 and tested constraints, not every future HYWE version/use.

Decision: no mandatory HYWE dependency for 05/08. Retain the isolated headless bridge and negative geometry evidence for research; do not promote reconstructed diagnostic polygons to native architectural output.

Why / alternatives: #27 proves real Python/JSON/.NET 10/Core connection and repeatability, not usable CAD. #28 compares actual Web rendering and Core data: centre-only containment does not constrain outlines; Size/seed/owned-cell conventions and greedy growth under-allocate; old/new-Z mismatch removes implicit upper boundaries. Area-monotone native repair cannot turn point-only contacts into positive-width room interfaces. Voronoi reconstruction gives a different footprint and still fails target allocations.

Consequences: strict native repair REJECTED and standalone native-plan engine UNSUITABLE for this spike. A constrained partitioning/allocation engine plus independent topology/access verification is needed. HYWE may later seed a concept only behind explicitly new acceptance tests; bridge PASS remains valid.

Evidence: [#27 real bridge/report](https://github.com/alirezamizbani/building-ai-studio/blob/2954647acdb14a7468ef1c1a9c34f834c7b9d37b/spikes/hywe/README.md), [#28 root causes/before-after](https://github.com/alirezamizbani/building-ai-studio/blob/ab6b48c90fdf946938bfed70ed3a6ff9bc404ff4/spikes/hywe_geometry/README.md), [40 geometry tests and generated evidence](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43843481296). Both PRs are unmerged; #28 depends on #27.
