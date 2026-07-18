# AI Engineering Book Lab

AI Engineering Book Lab is a no-signup learning environment for applied AI engineering. Learners predict behavior, edit a constrained Python file, run fixed checks, inspect normalized evidence, request progressive guidance, explain the result, and answer a changed transfer scenario. Deterministic checks control code mastery; generated prose never changes a score.

The browser experience keeps a local learning journal so returning learners can resume drafts, see lab-level progress, and follow evidence-based next-step recommendations without creating an account. Draft source and progress remain in that browser; the signed portfolio export remains the portable completion artifact.

The repository contains six contract-tested labs: typed function calling, grounded RAG, evaluation, bounded tool agents, secure agents, and production reliability. Every package includes passing, failing, and near-miss seeds.

## Run locally

With Python 3.12:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn booklab.api:app --reload --port 8080
```

For verification, install `requirements-dev.txt` as well, or use the `make` targets below; they resolve the pinned test dependency through `uv`.

Open `http://localhost:8080`. The judge path is **Try the secure-agent lab → predict → run → inspect evidence → request a hint → load prepared repair → run → explain → answer `block`**.

With Docker:

```bash
docker compose up --build --wait
```

## Verify

```bash
make verify-labs
make verify-flagship
make verify-analytics
```

The test matrix executes all 18 seed contracts and covers manifest traversal, snapshot token tampering/expiry/single-use behavior, snapshot hash binding, runner timeout and fixed-lab source policy, evidence authority, analytics reconciliation, transfer, and portfolio signing.

## Runtime modes and OpenAI key

Deterministic mode is the default and needs no key. It provides executed evidence, authored progressive hints, transfer checks, and mastery. The optional live adapter is disabled unless both `BOOKLAB_LIVE_FEEDBACK_ENABLED=true` and a server-side `OPENAI_API_KEY` are present. `OPENAI_MODEL` defaults to `gpt-5.6`; timeout and per-attempt request rate are bounded by `OPENAI_TIMEOUT_SECONDS` and `BOOKLAB_LIVE_FEEDBACK_LIMIT`.

`POST /api/v1/attempts/{id}/feedback/live` sends only lab identity and level, public objective descriptions, normalized evidence identifiers/outcomes/messages, authoritative demonstrated-objective identifiers, and requested hint level. It excludes learner source, scenario inputs and expected values, hidden tests, reference seeds, environment variables, snapshots, and credentials. Responses must match a strict extra-forbidden schema. Unsupported mastery and nonexistent citations are removed by the evidence validator; the model cannot alter code mastery. Stored provenance includes model, prompt version, timestamp, evaluation/snapshot identity, allowed evidence identifiers, and provider request id. Provider failures are sanitized and deterministic guidance remains available. In addition to the per-attempt limiter, the public API enforces a five-per-minute client budget for live feedback so fresh anonymous attempts cannot bypass the provider-cost guard.

The key is never needed for builds, documentation, deterministic tests, or code generation. It must never enter the browser, evaluation job, learner workspace, evidence, snapshots, logs, or repository. The ordinary suite uses mocked clients and makes no network call. An owner may deliberately perform one runtime-only smoke test with `BOOKLAB_LIVE_FEEDBACK_ENABLED=true make verify-live-feedback` after injecting the key through a runtime secret mechanism. Without explicit enablement the command reports a truthful skip.

To preserve judgeable evidence from an explicit live run, use `BOOKLAB_LIVE_FEEDBACK_ENABLED=true make record-live-feedback`. This writes `artifacts/recorded-feedback.json` atomically. The artifact contains sanitized feedback plus model, prompt version, generation time, provider request id, evaluation UUID, exact starter snapshot SHA-256, and the complete normalized evidence-id set. It contains no learner source, scenario input/expected values, hidden checks, reference solution, prompt body, or key. `make verify-recorded-feedback` fails when the artifact is absent or invalid; `make verify-recorded-feedback-optional` is the only target that permits absence. Verification checks the canonical checksum, package version, recomputed starter snapshot, evidence completeness, citation existence, and deterministic mastery authority. The artifact path is explicitly allowlisted by `artifacts/.gitignore` so the validated evidence file can be committed while other runtime artifacts remain ignored.

## Execution security boundary

The local evaluator is designed only for the six fixed educational labs. It uses a fixed entrypoint, no shell, isolated Python mode, a scrubbed environment and temporary directory, a deliberately reduced builtin table, a two-second timeout, CPU/address-space/file/descriptor/process limits on POSIX, bounded captured learner output, source size limits, and an AST policy that rejects imports, reflection, filesystem primitives, dynamic evaluation, and dunder access. These are useful layered controls but **not a general OS sandbox**. Do not accept arbitrary repositories, dependencies, commands, imports, or languages through this runner.

The local/demo handoff uses `LocalSnapshotBroker`: the orchestrator stages at most 32 KB, signs object identity, SHA-256, size and expiry as separately encoded token segments, then the evaluator consumes it once, independently verifies size/hash, and deletes it. The runner receives no storage credential.

For the hosted fixed-lab profile, the equivalent handoff is a short-lived object-specific signed Cloud Storage GET URL passed as Cloud Run Job metadata. The evaluator service account has no bucket IAM, verifies the expected hash and size before execution, rejects redirects and non-allowlisted storage hosts, and the orchestrator deletes the object after a terminal job. Logical consumption is recorded transactionally by `(attempt_id, snapshot_hash)` in Cloud SQL so task retries return the existing evaluation instead of rerunning. The current repository supplies the local semantics and deployment contract; deploying the private job/Cloud SQL topology still requires the project-specific Google Cloud provisioning gate.

Cloud Run Jobs are a pragmatic boundary for these fixed, import-free lab packages, not a general untrusted-code sandbox. General learner repositories require GKE Sandbox with gVisor, deny-by-default egress, Workload Identity, disposable namespaces, and escape/exfiltration/exhaustion testing.

## Persistence and deployment limits

`JsonStore` is a deliberate local/demo adapter. Attempts are scoped to an HttpOnly same-site browser session, creation is client-rate-limited, and demo retention is bounded by `BOOKLAB_DEMO_MAX_ATTEMPTS` (default 100), `BOOKLAB_DEMO_MAX_EVALUATIONS_PER_ATTEMPT` (default 20), and `BOOKLAB_DEMO_ATTEMPT_TTL_SECONDS` (default 86400); pruning removes dependent evaluations and feedback atomically. It is still safe only within one process and is not a Cloud SQL substitute. The provided Cloud Run demo configuration is therefore limited to one instance and synthetic resettable data; filesystem state may disappear on restart. Do not store real learner/cohort data in this profile. Before a multi-instance or non-synthetic launch, implement the documented transactional Cloud SQL repository, identity-backed authorization, idempotency constraints, scoped reset, migrations, backups, and restore tests.

The Cloud Run service refuses hosted startup without `PORTFOLIO_SIGNING_KEY`; local mode generates an ephemeral random key. Portfolio signatures use canonical JSON and have a verification endpoint. They are practice evidence, not accredited credentials.

## Lab authoring

Manifests are JSON-compatible YAML in `labs/*/lab.yaml`. An objective must have stable identity and scenario coverage. Commands are platform-selected; the browser cannot provide an executable command. The seed contract is: passing demonstrates every objective, failing does not pass, and near-miss has both passing and non-passing evidence. Reference seeds are excluded from the learner workspace; the judge-only prepared repair endpoint discloses when it loads one.

## Google Cloud

`deploy/gcp/cloudbuild.yaml` builds to Artifact Registry and deploys a public, single-instance synthetic demo. Manual submissions use Cloud Build's always-populated `BUILD_ID` as the immutable image tag. The Docker image includes the checked-in validated recorded-feedback artifact used for release evidence. Configure the signing secret in Secret Manager and substitute `_REGION`, `_REPOSITORY`, and `_SERVICE`. This is the judge profile, not the full production topology. The full target adds Cloud SQL, Cloud Tasks, a private orchestrator/feedback worker, object-specific snapshot staging, and one immutable Cloud Run Job image per lab package version. The evaluator identity gets no Secret Manager, database, queue, or general bucket role.

## Accessibility and privacy

The interface uses semantic controls, visible labels, keyboard-operable lab cards, responsive layouts, status regions, and does not require signup. The demo stores synthetic attempt content locally. Learner source and hidden checks are excluded from portfolio artifacts.

## Current release claim

This is a complete, judgeable deterministic vertical release with six validated lab contracts and an optional, gated, schema-validated live feedback adapter. A live-feedback claim in the submission additionally requires a generated artifact that passes `make verify-recorded-feedback`. The application is not approved for hostile arbitrary Python or multi-tenant production data; those claims remain gated rather than implied.
