# ADR 002 — GitHub Actions is bounded batch infrastructure

Version 1; 2026-11-16; proposed for review, records observed execution model.

Decision: use standard Actions runners for bounded tests, public-fixture jobs and artifact production. No persistent chat backend, project database or Windows application controller is hosted as an Actions job. Existing local HTTP acceptance servers live only for a test's duration.

Why / alternatives: actual DXF and MVP runs publish inspectable outputs cheaply; an always-running workflow would misuse ephemeral runners and lose durable state. A future interactive gateway and an authorized Windows bridge need separate lifecycles in 02; no second repository is required.

Consequences: explicit timeout/retention/resource scope, job logs and downloadable JSON/SVG/DXF; artifact expiry requires reproducible commands and committed small evidence. Keep working workflows unchanged here. Reusable setup/execution may be considered later only if it preserves permissions and PR trust boundaries.

Evidence: [main Foundation workflow](../../.github/workflows/foundation-ci.yml), [main cloud job](../../.github/workflows/cloud-smoke.yml), [#29 successful bounded product run](https://github.com/alirezamizbani/building-ai-studio/actions/runs/43864329630), [resource/workflow audit](../architecture/ACTIONS_REVIEW.md).
