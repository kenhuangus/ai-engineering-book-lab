.PHONY: test verify-labs verify-flagship verify-authoring verify-analytics verify-clean verify-recorded-feedback verify-recorded-feedback-optional verify-live-feedback record-live-feedback run
test verify-labs verify-flagship verify-authoring verify-analytics:
	UV_CACHE_DIR=$${UV_CACHE_DIR:-/tmp/booklab-uv-cache} uv run --isolated --with-requirements requirements-dev.txt python -m unittest discover -s tests -v
verify-live-feedback:
	@UV_CACHE_DIR=$${UV_CACHE_DIR:-/tmp/booklab-uv-cache} uv run --isolated --with-requirements requirements.txt python scripts/verify_live_feedback.py
record-live-feedback:
	@UV_CACHE_DIR=$${UV_CACHE_DIR:-/tmp/booklab-uv-cache} uv run --isolated --with-requirements requirements.txt python scripts/verify_live_feedback.py --record artifacts/recorded-feedback.json
verify-recorded-feedback:
	@UV_CACHE_DIR=$${UV_CACHE_DIR:-/tmp/booklab-uv-cache} uv run --isolated --with-requirements requirements.txt python scripts/verify_recorded_feedback.py
verify-recorded-feedback-optional:
	@UV_CACHE_DIR=$${UV_CACHE_DIR:-/tmp/booklab-uv-cache} uv run --isolated --with-requirements requirements.txt python scripts/verify_recorded_feedback.py --optional
verify-clean:
	docker compose build
run:
	UV_CACHE_DIR=$${UV_CACHE_DIR:-/tmp/booklab-uv-cache} uv run --isolated --with-requirements requirements.txt uvicorn booklab.api:app --reload --port 8080
