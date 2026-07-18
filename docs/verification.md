# Verification record

Date: 2026-07-17

## Automated suite

Command: `python -m unittest discover -s tests -v`

Result: **43 tests passed** after the release, UI, and adoption-loop reviews. The suite executes all six passing seeds, all six failing seeds, and all six near-miss seeds. Additional coverage includes manifest package traversal and duplicate scenario rejection, hosted custom-source rejection, request streaming limits, security headers, local runner import/filesystem/reflection/dunder rejection and reduced builtins, timeout and output bounds, requested snapshot hash mismatch, token expiry/tampering/size/single-use checks, evidence-grounded feedback, flagship failing-to-passing mastery, aggregate reconciliation, per-attempt reset isolation, evidence-driven pathway transitions, and seven static UI/accessibility contracts including browser-local continuity and visible recommendations. Live-feedback contract/security tests use a mocked client except for the separately recorded runtime artifact; they verify default-disable behavior, strict evidence-only inputs, unsupported mastery/citation removal, sanitized provider failure, per-attempt/client rate limiting, and stored provenance. Recorded-feedback tests cover sanitized serialization and valid binding, missing-artifact failure, checksum tampering, sensitive-field aliases, mastery partitioning, and recomputed-checksum snapshot/evidence rebinding attacks.

## Static validation

`python -m compileall -q -f booklab tests labs` passed. All six `lab.yaml` files passed `python -m json.tool`. `node --check static/app.js` passed. The canonical `make test` command uses an isolated uv environment and passed from the repository state.

## API smoke test

The pinned dependencies installed successfully into a clean temporary virtual environment. Uvicorn started with the standard asyncio loop. `GET /healthz` returned `{"status":"ok","mode":"deterministic","execution":"fixed_lab_local"}`. `GET /api/v1/labs` returned six labs. `GET /` returned the expected AI Engineering Book Lab HTML title.

## Environment constraints

The container runtime is not available in this workspace, so the Docker image and Compose health check were not executed here. No Google Cloud credentials or project configuration were used, so Cloud Build and the hosted IAM boundary remain deployment gates. A graphical browser automation surface was not available to this implementation worker; browser interaction requires a parent/browser QA pass. A separate authorized runtime verification generated `artifacts/recorded-feedback.json`; `make verify-recorded-feedback` now passes without an API call. This reviewer did not read the key or make a live API request.

## Release boundary

The public Cloud Run configuration enables `BOOKLAB_HOSTED_SEEDED_ONLY=true`. In that mode, the service accepts only byte-exact server-owned starter and prepared seed variants; custom source is rejected before evaluation. This prevents anonymous source from executing beside the web service's signing secret. Free-form editing remains local-only until the private no-secret job/GKE execution boundary is provisioned and tested.

The local JSON adapter and synchronous evaluator are a synthetic single-instance judge profile. Multi-instance persistence, private Cloud Run Jobs, Cloud SQL idempotency, and arbitrary repository execution are not claimed as complete. Optional live GPT feedback is implemented and mocked-contract tested, but it remains disabled by default and is not submission evidence until the owner deliberately runs `make verify-live-feedback` with runtime-only credentials.
