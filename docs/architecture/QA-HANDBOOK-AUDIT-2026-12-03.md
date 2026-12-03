# QA handbook audit — 2026-12-03, source admission slice

Reference: [QA handbook v1.0](https://chatgpt.com/space/page_49ae876e0d8c81918442da0a7792c3a4). Baseline PR #61 at 88aa7138628604e1c7469ceba1b2be21c5bc2170; main was d3dec60599a558304c089347352204d129c878fd at review. This is a narrow correction under C00/C09, not MFEB completion. No official benchmark was consumed.

## Findings and release gates

| Handbook gate | Evidence at pinned baseline | Status |
| --- | --- | --- |
| QA-01 / C01 | PlanBrief requires exactly six roles; broader SpatialProgram is allocation, not full building design. | OPEN P0 |
| QA-02 / C07 | Independent raw ASCII DXF witness is limited to axis-aligned rectangular polylines, known units. | PARTIAL P0 |
| QA-03 / C02,C09 | plan.js allowed selected/extracted text sources to retain previous manual generation; apply was offered for unregistered site proposals. | PATCHED, CI required |
| QA-04 / C01,C09 | SiteBinding supports only NORTH_POSITIVE_Y; no true-north proof or arbitrary rotation. | OPEN P0 |
| QA-05 / C04,C05 | Detailed PlanBrief limited to one floor and south entry; zoning is not complete multistorey design. | OPEN P0 |
| QA-06 / C03,C06 | Bounded graph search and R1 aperture repair exist; full diversity, repair benchmark and human evaluation unproven. | OPEN P1 |
| QA-07 / C09 | Real UI exists but source state admission inconsistent; human usability not established. | PARTIAL |
| QA-08 / C08,C10 | Scoped geometry, DXF and SVG readback; actual general CAD/BIM roundtrip and local application test not established. | PARTIAL P1 |
| QA-09 / C00,C11 | PRs #50–#61 form a partly stacked and partly sibling graph; main does not contain these changes. Six workflow runs on the pinned #61 head reported success, not full architecture acceptance. | OPEN P0 |

## Reproducer and change

1. Confirm a Brief or explicitly choose manual design after a PDF. Select a TXT source.
2. On the baseline, the extension whitelist does not invalidate manual mode for TXT, and EXTRACTED without DXF/Brief does not invalidate it either. Independent plan generation stays enabled; the user may mistake the file for the input.
3. Require a fresh source decision for any selected file and any analysis/reanalysis. Disable both detailed and program generation while pending. Only offer apply for a valid Brief or a server-issued site_ref. An unbound source remains visible for review and can be explicitly detached by the user. Mark north as contractual, not verified geographic north.

## Acceptance and evidence

Existing real-browser acceptance script now checks immediate and post-analysis gates, reanalysis invalidation, no apply for extracted text, explicit opt-in recovery, and continues the existing real solver and DXF overlay tests. The browser test is intentionally expected to fail on the old behavior. Test execution is required on the exact new SHA; no PASS asserted here. No new dependency or public contract change. Existing geometry, true-north, architectural quality and independent official acceptance gates remain open.

## Integration next step

Do not merge the stacked and sibling branches blindly. Reconcile #57/#58 against #61 at file and contract level, verify existing G0–G9 gates, then establish a single runnable integration baseline with exact SHA and actual desktop evidence. Keep main unchanged pending required acceptance.