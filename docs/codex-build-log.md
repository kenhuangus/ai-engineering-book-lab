# Codex build log

## 2026-07-17 — Deterministic release implementation

Request: implement the complete AI Engineering Book Lab repository while reserving the user's API key exclusively for later product runtime use.

Decisions: built a FastAPI orchestration boundary with a static no-build learner/instructor interface; implemented six fixed Python packages; made executed scenario evidence authoritative; kept feedback deterministic; created passing/failing/near-miss seeds; added prediction, progressive hint, explanation, transfer, mastery, recommendations, analytics, and signed portfolio paths. No API key was read or used.

Security revisions after independent QA: added a bounded, expiring, signed, single-use snapshot broker with separately encoded token segments and independent hash/size validation; added fixed-lab AST policy and POSIX resource limits; bounded learner output; eliminated the public default portfolio signing key; added canonical signature verification; truthfully constrained JSON persistence to a one-instance synthetic demo; documented the signed-URL/no-bucket-IAM hosted transport and GKE Sandbox gate.

Files: `booklab/`, `static/`, `labs/`, `tests/`, Docker and Google Cloud deployment files, README, license, Makefile, and this ledger.

Verification requested: all seed contracts, flagship learning loop, manifest traversal, snapshot integrity/tamper/expiry/single-use, timeout and source-policy controls, feedback authority, analytics reconciliation, portfolio integrity, syntax, container build, API smoke test, and browser journey.

Status: test results are recorded in `docs/verification.md`. Independent UX and security review caused two additional release changes: anonymous reset now deletes only the current opaque attempt, and hosted Cloud Run mode rejects every non-package source before execution. Cards are semantic buttons, focus is visible, the instructor navigation remains available on mobile, duplicate actions are guarded, and persistent retry text accompanies failures. An optional server-only live feedback adapter was subsequently added with explicit enablement, strict structured output, evidence-only inputs, deterministic post-validation, sanitized failures, rate limiting, and stored provenance; its tests use a mocked client and no key. The owner runtime workflow can now emit a sanitized recorded-feedback artifact whose verifier binds it to the exact package version, starter snapshot, evaluation UUID, evidence set, citations, and deterministic mastery. Cloud SQL multi-instance persistence, private Cloud Run Job execution, and arbitrary-code GKE isolation remain outside the implemented release claim.

## 2026-07-17 — Independent second-model release review

Scope: independently reviewed the Book Lab source, six package contracts, static UI, API boundary, Docker/Cloud Build configuration, recorded GPT feedback evidence, documentation, and verification setup without reading credentials or making a live API call.

Changes: added a public client-level live-feedback budget so anonymous fresh attempts cannot evade the per-attempt cost limit; reduced child-runner builtins and blocked reflection primitives; strengthened manifest validation for stable IDs, duplicate scenarios, and basic scenario/hint shape; strengthened recorded-artifact schema, secret-field alias, timestamp/hash, evidence, and exact mastery-partition verification; corrected hosted read-only UI labeling; included the recorded artifact in Docker; added GitHub Actions CI; and clarified the shipped synthetic FastAPI/static-JS/JsonStore judge profile versus the unimplemented React/TypeScript, PostgreSQL, queue/private-job, and authoring targets.

Verification: reran the full deterministic suite, recorded-artifact verifier, Python compilation, and JavaScript syntax check after changes. Docker/Compose, deployed Cloud Run/IAM, and public browser checks remain external gates.
# Adoption-loop improvement

- Added browser-local draft recovery and attempt resumption for returning learners.
- Added a personal learning-path summary with completion progress and resume/next-lab actions.
- Made catalog cards progress-aware and surfaced the existing evidence-based recommendation API after learning checks.
- Kept the privacy boundary explicit: drafts and progress remain local to the browser and no account is required.
