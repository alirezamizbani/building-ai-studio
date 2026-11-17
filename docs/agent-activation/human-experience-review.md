# Human Experience Reviewer — actual role handoff

MISSION_ID: CODEX-AGENTS-ACTIVATION-01. ROLE: human_experience_reviewer.
Actual generic Subagent `/root/activation_human_experience`, fork_turns=none,
using developer_instructions parsed from the existing role TOML. This is not
native profile auto-discovery. All product inspection was read-only by instruction,
not a separately verified OS sandbox. Status TASK_COMPLETE, not roadmap DONE.

Source: PR34 baseline0511f0db18d7bb95aafcc07380e379561d9aa098 and uncommitted
role/instruction improvements; product source matches main d3dec60. Frozen role
SHA256:71e2be5c55e1c8fb538d35072fd72951ab52d79021f827ac76312027600e7b0c.
AGENTS input SHA256:2c81b755c859919f649515bdfe141abfca52f08a40cbfb371c2887cd375e63ea.

## Actual findings returned to primary Codex

The expected journey DXF → staged requirements → plan of that same site is absent.
Two existing bounded paths share a gateway: DXF analysis and independent template
Brief generation. This is a BLOCKER against the future journey, not failure of the
already accepted bounded Studio scope.

| Priority | Source / reproduction | Finding |
|---|---|---|
| BLOCKER for target journey | frontend/app.js:86,128; gateway/dxf_web_app.py:85; gateway/plan_service.py:45 | Analyze DXF then navigate to /plan/: Brief is read from fixtures/plan_mvp/brief.json. File/boundary/units/provenance do not drive generation |
| MAJOR | frontend/plan.html:8,13; frontend/plan.js:53 | Four primary inputs plus30 spatial values at once; no staged questioning/unknown answer/review loop, solver budget exposed without user context |
| MAJOR | frontend/app.js:104; frontend/index.html:31 | Raw UNKNOWN units are honestly shown but no verified scale/boundary confirmation before design |
| MAJOR | frontend/plan.js:39,46 | A new request clears old results before success; generic error gives no exact invalid constraint/field; revising and comparing becomes difficult |
| MAJOR | frontend/plan.js:21; gateway/plan_service.py:307 | Three real plans and dimensions exist; no decision-oriented difference summary. Sample BedroomA edit is backend-defined, not user edit/preview/apply |
| MINOR | frontend/plan.js:53; frontend/plan.html:18 | Technical field labels, small English SVG text and raw JSON Diff; accessibility usability NOT_TESTED |

Preserve strengths: explicit NEEDS_DESIGN_REVIEW/UNVERIFIED, actual downloadable
models/reports/DXF readback, UNKNOWN versus INFEASIBLE and honest disabled Undo.

## Performance, quality and ease-of-use recommendations

- First clarify provenance/current scope in the existing UI: analyzed DXF versus
  independent test Brief. Acceptance: users identify geometry origin before generation;
  no imported-file origin fabricated. This is the first gate of the proposed next work.
- Reuse existing Brief/form/API for staged required inputs and a revisable summary,
  one necessary question at a time with reason and unknown where safe. Verified
  answers persist; budget/algorithm detail belongs in advanced controls.
- Reuse validation and model reports for field-linked errors and evidence-based option
  comparison (circulation area/target deviations), retaining previous valid downloads
  until new results are accepted. All displayed numbers must match model artifacts.
- Polling every250ms at frontend/plan.js:44: propose bounded backoff/hidden-page pause
  and status recovery using the same API. Before/after request count and terminal
  status latency must be measured; actual benefit NOT_MEASURED, no invented percentage.
- Persian labels, aria-describedby errors, readable human Diff, keyboard/200% zoom
  and screen-reader checks; those usability tests have not been executed.

Options: A scope/provenance explanation only (smallest but no complete target flow);
B staged needs on existing Studio with provenance/unit/boundary gates (recommended
for owner-scoped planning); C simultaneous AI/editor/CAD expansion (high scope/risk).
Recommendation is not approval to implement. No essential owner question in this
bounded review; primary Codex retains decisions and next-mission authority.

## Evidence and limitations

Actually parsed role with tomllib, checked SHA256, read source via cat/rg/nl and
inspected three prior-main PNGs with view_image:01-brief,02-three-plans,03-version-diff
under /workspace/studio-final-main-linux. Those were existing main evidence, not a
fresh browser run/user study by the specialist. Existing browser.json had23 downloads
and valid negative outcomes; specialist did not rerun those tests. Some combined
reads truncated; targeted code reads support findings. No product edit/commit/API/
paid model/child spawn/engineering approval occurred. Human study and native profile
execution NOT_TESTED. NEXT_OWNER: primary Codex → development coordinator via file.

Selected actual source hashes:
frontend/app.js 9178c2f4b12035d52702466789736074df57c67e94ab4b79124a6d1f11e0f408
frontend/plan.js f292a09721157378c822a3bff887fba3cc460e849753aea8b98366e0e9493710
frontend/plan.html 6c706116d84eb62d05bfc7e669bda037eed54f3891a9bf85a325a0a04b7f2c16
gateway/plan_service.py 9386577f3327353936d57ea6573b2bf3806dbd30dda034b2f5c9033e448800f3

## Separate fresh browser evidence produced by primary Codex

After the specialist finished, primary Codex ran a bounded loopback Chromium156.0.8078.79
flow: actual public multi-line.dxf upload/analysis → navigation to10×8 template Brief;
then reused the existing plan browser acceptance:3 loaded SVGs/23 downloads, actual
sample Diff, invalid/UNKNOWN/INFEASIBLE and disabled Undo; zero JS errors. This does
not prove site extraction or staged interview, and was not run by the reviewer.
Temporary evidence at /tmp/activation-ui; a small reproducible summary is committed
with the activation report. No product source changed or permanent server remains.
