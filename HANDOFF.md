# AI Engineering Book Lab — Codex Implementation Handoff

## 1. Mission

Implement AI Engineering Book Lab as a working, testable Education submission for OpenAI Build Week. The platform converts AI-engineering concepts into runnable project laboratories. Learners predict behavior, modify code, run isolated evaluation, inspect evidence, receive progressive guidance, explain the result, and apply the concept to a changed scenario. Deterministic evidence controls code mastery; GPT-5.6 adapts instruction without becoming the grading authority.

This repository is independent from AgentFlight Recorder. Do not import its trace schema, detectors, replay engine, security fixtures, dashboard, database, copy, screenshots, or video assets. The secure-agent lab teaches a learner to implement controls; it does not investigate arbitrary agent runs or reconstruct incidents.

## 2. Required reading order

Before changing code, read `PRD.md`, `ARCHITECTURE.md`, and `DETAIL-DESIGN.md` in full. Then inspect the repository, current tests, lab packages, environment setup, and implementation status. Treat the PRD as the product and learning contract, the architecture as the component and isolation model, and the detailed design as the initial implementation specification. Resolve conflicts by protecting the complete learner loop, evidence authority, and runner isolation.

## 3. Product outcome

A learner must be able to start without signup, read observable objectives, make a prediction, edit permitted files locally, run evaluation, inspect a failed requirement, request a restrained hint, repair the implementation, rerun it, explain what changed, complete a transfer task, and export signed practice evidence. The shipped instructor view exposes reconciled aggregate demo analytics; package import, publication, assignments, and cohort identity remain target capabilities.

## 4. Release scope

The shipped release is a static HTML/CSS/JavaScript learner and aggregate-instructor interface backed by FastAPI, a bounded single-process `JsonStore`, six fixed manifest-controlled labs, a constrained synchronous evaluator, deterministic evidence and mastery, progressive hints, optional evidence-grounded GPT-5.6 feedback, deterministic pathway recommendations, aggregate demo analytics, and signed practice-evidence export. Its Google Cloud judge profile is one public Cloud Run instance built through Artifact Registry with a Secret Manager signing key. React/TypeScript/Monaco, Cloud SQL, Cloud Tasks, private evaluator jobs, author publication, identity-backed cohorts/assignments, and a configurable skill graph remain target architecture and are not shipped claims.

The six complete labs cover structured outputs and function calling, RAG and citations, AI application evaluation, tool-using agents, secure agents, and production reliability. Each lab requires passing, failing, and near-miss seeded solutions; fixed objectives; deterministic checks; a concept rubric; progressive hints; one explanation task; one changed transfer scenario; and a package contract report.

## 5. Learning and model contract

Code correctness comes from executed tests, scenario checks, and explicit policy rules. GPT-5.6 may adapt explanation, identify misconceptions, select a next experiment, or evaluate a constrained learner explanation against cited evidence. It cannot change test outcomes, mark code mastery without rubric evidence, reveal hidden tests, or supply an unrequested full solution.

Deterministic mode provides the complete evaluation loop and authored initial guidance without an API key. The checked-in recorded-feedback artifact is release evidence tied to a lab version, snapshot hash, evaluation, and evidence set; the shipped interface does not present it as an interactive feedback mode. Live feedback is available only with explicit server-side Platform configuration, and the interface labels deterministic versus live guidance.

Do not commit a key or expose it to learner code, browser code, logs, snapshots, fixtures, or portfolio artifacts. Learner work is untrusted input and must not become instructions to the platform or model beyond the bounded feedback schema.

## 6. Runner and integrity invariants

Evaluation executes as an unprivileged identity with fixed commands, dependencies, editable paths, CPU, memory, process, output, and time limits. Network access is disabled unless a lab explicitly uses a local mock service. Input archives reject traversal and links. Hidden tests and reference solutions never enter the learner workspace or GPT-5.6 prompt. Every attempt is tied to an immutable workspace hash, lab version, evaluator version, and evidence bundle. Aggregate analytics must reconcile with underlying attempts.

The platform must distinguish learner-code failure, lab-package failure, runner failure, and model-feedback failure. A model outage cannot erase deterministic evidence. A passing implementation does not by itself prove conceptual transfer; code correctness, explanation, and transfer remain separate artifacts.

## 7. Implementation scope

The implementation includes manifest validation, the constrained fixed-lab runner, starter workspaces, seeded solutions, evidence model, rubric, prediction, hints, repair, explanation, transfer, mastery, recorded and optional live feedback, six contract-tested labs, deterministic pathway recommendations, aggregate demo analytics, signed practice evidence, accessibility, resilient product states, deployment configuration, and submission evidence.

Do not build a general cloud IDE or unrestricted repository runner. Do not add a lab without package contracts. Every implemented capability must preserve the complete, deployable flagship learner experience.

## 8. Required verification

`make verify-flagship` tests prediction, failing seed, passing seed, near-miss seed, evidence, rubric, hint level, explanation, transfer, and UI contracts. `make verify-labs` validates all six packages and seeded solutions. `make verify-analytics` reconciles aggregate metrics against attempt fixtures. `make verify-clean` builds the application and runner from clean state. Recorded and live feedback require separate verification. Author publication has no verification command because it is not implemented in the shipped profile.

Measure attempts to mastery, hint depth, evidence-view usage, explanation revision, transfer performance, completion, and learner-reported confidence. Any pilot must identify sample size, procedure, results, and limitations and must not be presented as proof of general educational effectiveness.

## 9. Codex build record

Keep most core implementation in one primary Codex thread so the project has a defensible `/feedback` session ID. Maintain `docs/codex-build-log.md` with date, request, decisions, files changed, tests requested, tests run, failures, human revisions, and accepted result. Codex-generated lab defects, hints, rubrics, or tests are candidates until human review and package contracts accept them.

At the end of every work session, update the build log and a status section containing completed behavior, failing checks, current lab-contract results, decisions, next task, and risks. A new session must read this handoff, the design documents, build log, and latest verification output before implementation.

## 10. First prompt for a new Codex session

Use the following prompt from the repository root:

> Read HANDOFF.md, PRD.md, ARCHITECTURE.md, and DETAIL-DESIGN.md in full. Inspect the repository, lab packages, and tests. Summarize implementation status against the release gates, identify contradictions or missing prerequisites, and propose the smallest complete secure-agent learning slice. Do not write code until the plan names the files, learning objectives, runner controls, acceptance tests, and verification commands. After I approve the plan, implement the first working slice, run the relevant tests, and update docs/codex-build-log.md.

## 11. Definition of submission-ready

Submission-ready means the no-signup hosted seeded journey and clean Docker path work; all six lab contracts and runner-boundary tests pass; deterministic evidence controls mastery; live guidance is explicitly labeled; the recorded GPT-5.6 artifact passes its strict verifier; recommendations and aggregate instructor analytics are evidence-linked; portfolio artifacts exclude hidden tests; the repository has a license and complete README; and the Devpost entry includes the Education category, repository, judge path, video, and primary `/feedback` session ID. The human pilot, instructor publication workflow, Cloud SQL/private-job topology, and general untrusted-code execution remain external gates and cannot be claimed as shipped.
