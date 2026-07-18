# AI Engineering Book Lab — Architecture

> Release status (2026-07-17): the shipped application is a static JavaScript UI and FastAPI service with a synchronous, fixed-lab evaluator and a single-process `JsonStore`. The public Cloud Run configuration is an anonymous, one-instance, resettable synthetic demo and accepts only byte-exact packaged starter/seed variants. It is not the React/TypeScript, PostgreSQL, Cloud Tasks, private Cloud Run Job, or instructor-authoring platform described as the target architecture below. Those target components are explicit future gates, not shipped claims.

## 1. Architectural approach

The release uses a static JavaScript learning workspace backed by a FastAPI orchestrator, JSON demo store, and bounded local fixed-lab evaluator. Educational content and scenario contracts are versioned lab packages. Deterministic evaluators establish observable correctness; optional GPT-5.6 feedback converts normalized evidence into instructional prose without becoming the grading authority.

## 2. System context

```mermaid
flowchart TD
    L["Learner"] --> UI["Learning workspace"]
    I["Instructor or author"] --> PKG["Versioned lab packages"]
    UI --> ORC["Lab orchestrator"]
    ORC --> PKG
    ORC --> RUN["Isolated evaluator"]
    RUN --> EV["Evidence bundle"]
    ORC --> M["GPT-5.6 feedback"]
    EV --> M
    ORC --> DB["Progress store"]
```

## 3. Components

The learning workspace renders the catalog, objectives, instructions, one controlled `solution.py` view, terminal results, evidence, hints, and mastery report. In hosted seeded-only mode, source is intentionally read-only and the UI labels it as a server-owned variant; prepared packaged repairs remain available for the judge flow.

The lab registry validates manifests and resolves exact package versions. It never silently changes an active attempt to a newer lab version.

The orchestrator creates opaque anonymous attempts, uses the starter or a packaged seed, invokes evaluation synchronously, requests optional feedback, and records synthetic local progress. It owns the state machine but does not accept arbitrary hosted source.

The shipped evaluator creates an ephemeral directory, uses isolated Python mode with a scrubbed environment and reduced builtin table, applies POSIX limits where available, invokes a fixed `handle()` entrypoint without a shell, sanitizes bounded output, and returns evidence. It is defense in depth for six package-owned fixed labs, not a general OS sandbox.

The feedback service sends GPT-5.6 only lab identity/level, public objectives, normalized evidence identifiers/outcomes/messages, authoritative demonstrated-objective identifiers, and hint level. It excludes source, diffs, scenarios, expected values, hidden checks, and credentials. It validates strict structured output and removes unsupported claims/citations.

The progress store records user-local identity, attempts, lab versions, evidence summaries, hint history, and demonstrated outcomes. The hackathon demo can operate without external authentication by using an anonymous local profile.

## 4. Learning flow

```mermaid
sequenceDiagram
    participant Learner
    participant Lab
    participant Runner
    participant GPT as GPT-5.6
    Learner->>Lab: Start selected project
    Learner->>Lab: Submit code change
    Lab->>Runner: Evaluate isolated workspace
    Runner-->>Lab: Tests and evidence
    Lab->>GPT: Objectives, diff, evidence
    GPT-->>Learner: Grounded feedback and hint
```

## 5. Lab package model

A package contains `lab.yaml`, instructions, starter files, public tests, hidden scenario tests, fixtures, rubric, hint templates, and an optional reference solution excluded from the learner workspace. The manifest declares identifier, version, title, level, estimated duration, objectives, prerequisites, permitted edit paths, commands, resource limits, and evaluator configuration.

## 6. Evidence and mastery model

An `Attempt` links a learner, cohort, lab version, workspace snapshot hash, and timestamps. An `EvaluationRun` records commands, environment version, exit status, and evidence items. An `EvidenceItem` records check identifier, outcome, message, sanitized details, and source location. A `LearningOutcome` is demonstrated only when its rubric expression over evidence is satisfied. `Feedback` records the model, prompt version, cited evidence, hint level, and response. `SkillNode` and `SkillEdge` define prerequisites and related competencies. `Cohort` and `Assignment` define instructor scope. `PortfolioArtifact` references demonstrated outcomes without exposing hidden checks.

## 7. Deployment

The shipped Google Cloud configuration packages the static UI and FastAPI service as one public Cloud Run service. It keeps one instance and `/tmp` JSON state for a resettable synthetic demo; state may disappear on restart. Secret Manager supplies only the portfolio signing key. Live GPT feedback remains disabled unless separately configured with a server-side key.

The following is the target topology, not an implemented deployment: Cloud SQL for durable progress, Cloud Storage snapshot staging, Cloud Tasks, an authenticated orchestrator/feedback worker, and private immutable evaluator jobs with no application secrets.

For the six fixed Python labs in the release, an authenticated orchestration worker starts a Cloud Run Job from a prebuilt lab image with a dedicated no-privilege service account, bounded CPU and memory, short task timeout, zero retry for learner failures, fixed manifest commands, and no application secrets. This is a pragmatic judge and pilot profile, not a claim that Cloud Run Jobs are a general untrusted-code sandbox. If the product later accepts arbitrary repositories, dependencies, commands, or languages, execution moves to a separate GKE Sandbox pool using gVisor, NetworkPolicy, resource quotas, Workload Identity, and disposable namespaces. The public web service never executes learner code directly. Local Docker Compose remains the canonical full local evaluation path.

## 8. Trust boundaries and controls

Learner code executes only inside the evaluation boundary. The evaluator receives no application database credentials, model keys, queue permissions, or bucket write credentials. Release lab images contain pinned dependencies, and the orchestrator selects commands from a signed manifest rather than learner input. CPU, memory, output size, execution time, and artifact size are bounded. The fixed-lab Cloud Run Job profile forbids labs that require unrestricted network or arbitrary dependency installation. A GKE Sandbox profile is required before accepting general untrusted code and must apply deny-by-default egress. Source and logs are sanitized before model use. GPT-5.6 cannot modify rubric results or execute learner code.

## 9. Reliability

Each lab package has contract tests that run seeded passing, failing, and near-miss solutions. Evaluations are reproducible from package version and source snapshot hash. If GPT-5.6 is unavailable, deterministic results remain visible and the application provides authored feedback. Cross-instance persistence and job idempotency are target-topology gates, not properties of `JsonStore`.

## 10. Technology choices

The implementation uses Python 3.12, FastAPI, Pydantic, static JavaScript/CSS, Docker, and `unittest`; `uv.lock` pins the application dependency graph. The hosted demo uses Cloud Run, Artifact Registry, and Secret Manager for the signing key. PostgreSQL, React/TypeScript/Monaco, Cloud Run Jobs, Cloud Tasks, Cloud Storage, and author publication are future target components. GKE Sandbox is a gated profile before arbitrary untrusted code is accepted. The official OpenAI SDK calls GPT-5.6 with structured outputs only when runtime configuration explicitly enables it.

## 11. Codex and GPT-5.6 responsibility boundary

Codex supports construction of the platform and educational assets: it implements the manifest validator, orchestrator, evaluator, interface, tests, deployment path, seeded defective solutions, and candidate explanations. Human review checks every lab against its objectives and prevents accidental answer leakage. GPT-5.6 operates inside the learner experience by adapting explanations, misconceptions, hints, and next experiments to validated evidence. Deterministic tests and rubric expressions remain authoritative for mastery, so model fluency cannot convert a failed implementation into a passing result.

## 12. Judge-ready execution profile

The preferred path is a hosted anonymous demonstration with the secure-agent lab preloaded, a reset action, and no account creation. The fallback is one Docker Compose command. If no OpenAI key is available, deterministic evaluation and prevalidated sample feedback remain testable and are labeled accordingly; live adaptive feedback requires a configured key. The judge can inspect the exact evidence behind every outcome and can load seeded failing or passing workspaces to verify rubric behavior.

## 13. Learning-experience architecture

The orchestrator models prediction, implementation, evidence inspection, explanation, and transfer as separate attempt artifacts. This prevents a passing test suite from being presented as complete mastery and prevents model feedback from replacing learner work. The learner can disagree with generated feedback and rerun evidence without penalty.

Progressive hints are selected using the failed objective, current evidence, previous hint level, and learner request. The system does not automatically expose a code-level hint. Feedback UI separates `What happened`, `Why the evidence indicates it`, and `What to try next`. It never labels stylistic model preferences as failed requirements.

Instructor authoring is file-based and testable. A package linter checks objectives, rubric coverage, seeded solutions, hint ordering, estimated runtime, editable paths, and answer leakage. A preview command renders the learner experience locally from a package without publishing it.

## 14. Product experience states

The learner journey explicitly designs first visit, loading workspace, editing, queued evaluation, running evaluation, partial results, feedback unavailable, hint available, completed objective, and completed lab states. Evaluation failures distinguish learner-code failure from platform failure. A reset preserves attempt history while restoring starter files. The hosted path uses no signup and reaches the first executable task in one interaction.

## 15. Model-access modes

`deterministic` mode runs the workspace, evidence rules, rubric, hint templates, transfer check, and mastery calculation without an API key. The validated recorded-feedback artifact is release evidence for an exact seeded snapshot and is not exposed as an interactive interface mode. `live-feedback` is enabled only by server-side Platform configuration and generates schema-validated feedback for the current snapshot. The model never receives hidden tests or credentials and never sets code mastery.

## 16. Release topology and scaling boundary

The target production topology separates public learner requests, evaluation orchestration, Cloud Run Job execution, evidence normalization, and private feedback work; it uses Cloud SQL, Cloud Storage, and Cloud Tasks. That topology is not provisioned by this repository. The shipped Cloud Build profile is a single-instance synthetic judge service using seeded-only execution and local JSON persistence. Commands, files, dependencies, and limits are fixed by versioned manifests, not learner input. It does not claim unrestricted multi-tenant code execution, a pilot cohort deployment, or general cloud-IDE scale; those claims require the private-job/Cloud SQL topology and, for arbitrary code, the GKE Sandbox security gate.
