# Building AI Studio V8.4.1 — design audit correction

Parent commit: `13d75dd8378613572d794493b07ea75943c0cf94` (immutable V8.4).
New source SHA-256: `f76887e1e70de9dfe0bb55bb370ef2c0c9a588763709d200d3d69ebdbe86b969`.

All ten modules, all seven maturity layers, all nine scientific branches, and all 548 original node/subgraph IDs and their scope paths are preserved. The correction changes execution/result ownership, resource settlement, solver statuses, formulation input joins, explicit independent verification checks, matched intervention evidence, read-only mapping preflight, metric coverage, UI command routing and held-out evaluation discipline. It does not begin detailed L3-02 research, change product code, or establish runtime/scientific acceptance.

## Validate from this directory

```sh
python registry.py validate --baseline ../v8.4/MASTER-V8.4.txt
python -m unittest discover -s .
python registry.py generate > /tmp/MASTER-V8.4.1.mmd
```

`audit-contracts.json` specifies selected joins and required/forbidden edges, not an executable state machine. `CHANGELOG.json` and `V8.4-to-V8.4.1.patch` document the changes. `validation.json` records structural checks, not product tests. Full Mermaid rendering, comprehensive semantic edge typing, generic version editing, complete scientific validation and runtime tests remain open. The canonical V8.4 baseline must not be replaced or modified.
