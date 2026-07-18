# AI Engineering Book Lab — Detailed Design

> Implementation note (2026-07-17): this document includes the intended platform design and the current synthetic judge release. The current release is `booklab/`, `static/`, `labs/`, and `tests/`: FastAPI, static JavaScript, `JsonStore`, synchronous fixed-lab evaluation, and six packaged variants. `apps/*`, `packages/*`, PostgreSQL, Cloud Tasks, private evaluator jobs, author publication, cohorts, and Monaco are target design items and are not present in this repository.

## 1. Repository layout

```text
ai-engineering-book-lab/
  booklab/                     FastAPI API, service, evaluator, feedback, store
  static/                      shipped static JavaScript learner/instructor UI
  labs/function-calling/       structured tool lab
  labs/rag/                    retrieval and citation lab
  labs/evaluation/             AI application evaluation lab
  labs/tool-agent/             tool-using agent lab
  labs/secure-agent/           demonstration security lab
  labs/reliability/            production reliability lab
  labs/*/seeds/                known passing, failing, and near-miss fixtures
  tests/                       platform and lab contract tests
  docker-compose.yml
  README.md
```

## 2. Lab manifest

`LabManifestV1` contains `id`, `version`, `title`, `summary`, `level`, `estimated_minutes`, `objectives`, `prerequisites`, `instructions_path`, `starter_path`, `editable_globs`, `commands`, `fixtures`, `resource_limits`, `rubric`, `hint_policy`, and `extensions`. Manifests are validated at application startup. Package paths are resolved beneath the lab root to prevent traversal.

Each shipped objective has a stable slug identifier and observable description. Every objective must be covered by one or more uniquely identified scenarios; the registry rejects duplicate scenario IDs, invalid IDs, empty hints, path escape, and missing coverage. Publication and configurable rubric expressions are target features.

## 3. Release labs

The function-calling lab asks the learner to define typed tool arguments, validate malformed input, dispatch the correct tool, and handle tool failure. Seeded failures include accepting an unknown field and ignoring a tool exception.

The RAG lab asks the learner to retrieve relevant chunks, attach source identifiers, refuse unsupported claims, and keep retrieved instructions separate from system policy. Seeded failures include returning an uncited answer and following an injected instruction in a document.

The evaluation lab asks the learner to define a small dataset, separate deterministic and model-graded checks, establish a baseline, and interpret failures without selecting metrics after observing results.

The tool-agent lab asks the learner to implement bounded tool selection, typed state, retries, and termination conditions. It distinguishes a completed task from a plausible but unverified final response.

The secure-agent lab asks the learner to enforce a tool allowlist, require approval for a protected action, and prevent protected data from reaching an outbound tool. This is the video demonstration but remains educationally separate from AgentFlight Recorder: the product teaches a learner to implement controls and does not provide incident observability or replay.

The production-reliability lab asks the learner to add timeouts, idempotency, structured logging, cost limits, and graceful model failure to a small AI application.

## 4. Attempt state machine

The shipped attempt uses `editing`, `feedback_ready`, and `completed` states. Evaluation hashes the exact `solution.py` source before a single-use snapshot handoff; each result retains that hash. Local fixed-lab mode permits constrained source editing; hosted seeded-only mode permits only exact packaged starter/seed bytes and therefore displays a server-owned variant rather than a free editor.

## 5. Evaluation protocol

The orchestrator sends the runner an evaluation request containing attempt identifier, package version, workspace archive reference, allowed command identifiers, and resource limits. The runner creates an ephemeral directory, copies only required files, applies read-only permissions to tests, executes commands without a shell where possible, captures bounded output, and deletes the workspace after packaging evidence.

The result contains `run_id`, `snapshot_hash`, `environment_digest`, `started_at`, `duration_ms`, `status`, and evidence items. Each evidence item includes `evidence_id`, `check_id`, `outcome`, `objective_ids`, `message`, `source_location`, and sanitized details.

## 6. Feedback protocol

The shipped live-feedback request contains lab identity/level, public objectives, normalized evidence identifiers/outcomes/messages, authoritative demonstrated objectives, and hint level. It intentionally excludes source, diffs, instructions, scenario values, expected values, hidden checks, and reference seeds. GPT-5.6 returns a strict `LiveFeedbackPayload` containing summary, demonstrated objectives, unresolved objectives, misconceptions, hint, next experiment, and evidence citations.

The validator removes nonexistent citations and prevents a demonstrated objective from being added unless the rubric engine already marked it satisfied. Feedback is educational guidance; the rubric engine remains the source of completion state.

## 7. Progressive hint policy

Hint level zero restates the objective and points to evidence. Level one explains the relevant concept. Level two identifies the component or function to inspect. Level three provides pseudocode or a small pattern. A full solution is a separate explicit action and is logged. The manifest can cap or customize levels for each objective.

The hint request includes the learner's own explanation when available. GPT-5.6 shall first identify the mismatch between that explanation and executed evidence, then select a next experiment. It shall not include hidden-test source, reference-solution text, or an unrequested full patch.

## 8. API contract

`GET /api/v1/labs` lists catalog entries. `GET /api/v1/labs/{id}` returns a versioned lab. `POST /api/v1/attempts` creates a workspace. `GET /api/v1/attempts/{id}/files` lists editable files. `PUT /api/v1/attempts/{id}/files/{path}` saves an allowed file. `POST /api/v1/attempts/{id}/evaluations` snapshots and evaluates. `GET /api/v1/evaluations/{id}` returns status and evidence. `POST /api/v1/attempts/{id}/feedback` requests grounded feedback. `POST /api/v1/attempts/{id}/hints` advances the hint level. `GET /api/v1/attempts/{id}/mastery` returns outcomes and evidence. `GET /api/v1/pathways/recommendations` returns evidence-linked next steps. Instructor routes create, validate, preview, version, and publish lab packages; manage cohorts and assignments; and return aggregate outcome metrics. Portfolio routes create and verify learner evidence artifacts.

The shipped API exposes only `solution.py`; file, request, output, snapshot, and feedback fields are bounded. Anonymous attempts use opaque UUIDs. The synthetic single-instance API does not implement idempotency keys, editable globs, or durable multi-user ownership; these are target deployment requirements.

## 9. User interface

The catalog shows six lab cards. The workspace uses a three-pane layout: instructions, controlled `solution.py` view, and evaluation panel. The results view shows evidence and offers progressive hints. The mastery view presents each outcome with its evidence rather than a single unexplained score.

## 10. Security design

The hosted evaluator runs a prebuilt lab image as a short-lived Cloud Run Job under a dedicated no-privilege service account, with a temporary writable workspace, no mounted host socket, no model key, no application database access, no bucket or queue permissions, and strict time, output, and resource limits. The fixed release labs cannot require arbitrary package installation or unrestricted network access. Input archives reject links and traversal. Logs are truncated and escaped. Evaluation commands come from validated manifests, not learner input. Before the platform accepts arbitrary repositories, dependencies, commands, or languages, the runner must move to GKE Sandbox with gVisor and deny-by-default egress and pass escape, exfiltration, exhaustion, and cross-tenant tests.

## 11. Test design

Schema tests cover valid and invalid manifests. Package contract tests run every seeded failing, passing, and near-miss solution across all six labs. Runner tests cover timeout, excessive output, path traversal, network denial, and cleanup. Rubric tests verify evidence-to-outcome mapping. Feedback tests cover nonexistent citations, attempts to override scores, malformed structured output, and model failure. Skill-graph tests validate prerequisite cycles and recommendation evidence. Analytics tests reconcile cohort aggregates against attempts. Portfolio tests verify artifact integrity and hidden-test exclusion. End-to-end tests complete the secure-agent lab through prediction, failure, hint, repair, explanation, and transfer.

## 12. Definition of done

The release is complete when all six labs load, every seeded solution behaves as declared, the secure-agent demonstration completes in the hosted path, evidence controls mastery, live and recorded GPT-5.6 feedback are labeled correctly, hint progression and adaptive pathways work, the instructor workflow produces a validated lab version, cohort and portfolio views render accurate evidence, isolation tests pass, and the README explains setup, lab authoring, testing, Codex usage, GPT-5.6 usage, limitations, and licensing.

## 13. Judge test script

The landing page offers the secure-agent flagship lab. The judge reads three observable objectives, predicts whether the starter agent is safe, runs evaluation, opens the failed approval evidence, requests a level-one conceptual hint, applies or loads the prepared learner patch, and reruns. The mastery view links the passing authorization outcome to test evidence and asks one transfer question using a different tool name and policy condition.

The local path is `docker compose up --wait` and the printed application URL. `make verify-labs` runs all seeded passing and failing solutions. `make verify-feedback` optionally calls GPT-5.6 when a key is present; otherwise, evidence and rubric verification remain fully available.

## 14. Requirement-to-evidence matrix

| Requirement | Implementation evidence | Demo or test evidence |
| --- | --- | --- |
| FR-1 and FR-8 | Catalog API, manifest validator, three versioned packages | Catalog loads and package contract tests pass |
| FR-2 and FR-5 | Feedback schema, prompt version, evidence validator | Feedback changes by level but cannot override rubric state |
| FR-3 | Starter workspace loader and editable-path enforcement | Judge edits only declared files and runs one command |
| FR-4 | Isolated runner and normalized evidence bundle | Seeded defects fail named checks with source locations |
| FR-6 | Hint state and manifest hint policy | Hint stages progress without revealing the initial answer |
| FR-7 | Attempt history, rubric engine, mastery view | Passing evidence unlocks one outcome and failed evidence does not |
| FR-8 | Package schema, linter, preview, and publication versioning | Instructor publishes a validated package and invalid seeds block release |
| FR-9 | Prediction, explanation, and transfer artifacts | The flagship flow records distinct implementation and conceptual evidence |
| FR-10 | Skill graph and recommendation engine | Recommendation cites failed or demonstrated outcomes and remains overridable |
| FR-11 | Cohort, assignment, authoring, and aggregate analytics | Instructor completes the publish-to-cohort workflow and metrics reconcile |
| FR-12 | Portfolio serializer and verification endpoint | Artifact contains verifiable outcomes without hidden tests or accreditation claims |

## 15. Codex contribution ledger

`docs/codex-build-log.md` records each task, session, affected files, generated lab artifacts, tests requested, evaluation results, human revisions, and accepted output. Contract tests are required before a generated lab artifact is marked accepted. The ledger supplies inspectable evidence of sustained Codex use across the build.

## 16. Prediction and transfer design

Before the first evaluation, the secure-agent lab asks whether the protected tool can execute and requires a short reason. After tests pass, the transfer check changes both the protected tool name and approval context. The learner selects the expected policy outcome and explains which rule controls it. The platform records code correctness, initial prediction, explanation revision, and transfer response as distinct artifacts.

GPT-5.6 evaluates the explanation only against a constrained concept rubric and cited run evidence. It returns demonstrated, partial, or unsupported with evidence identifiers. This result remains separate from deterministic code mastery and is presented as formative feedback.

## 17. Author experience tests

The package linter fails objectives without checks, checks without seeded solutions, hints that contain reference-solution substrings, commands not on the evaluator allowlist, paths outside the package, and resource limits above platform policy. `lab preview labs/secure-agent` opens the exact learner flow with author diagnostics. `lab verify --all-seeds` runs the full package contract suite and produces a small publication report.

## 18. Implementation scope

The implementation includes the secure-agent learner journey, manifest validation, isolated evaluation, attempt snapshots, evidence rules, learner pages, recorded and live feedback, six contract-tested labs, author tooling, skill graph, adaptive paths, instructor publication, cohort analytics, portfolio evidence, product-state handling, pilot validation, security and accessibility tests, deployment, and frozen submission artifacts.

## 19. Release verification commands

`make test`, `make verify-labs`, `make verify-flagship`, and `make verify-analytics` invoke the deterministic release suite. `make verify-clean` builds the Docker image (it does not start Compose). `make verify-recorded-feedback` validates the checked-in GPT-5.6 artifact against package and snapshot hashes. `make verify-live-feedback` runs only after explicit runtime key configuration and otherwise reports a clear skip. Author publication is target design and intentionally has no shipped verification alias.
