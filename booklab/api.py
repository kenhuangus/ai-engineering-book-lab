from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .service import BookLabService
from .live_feedback import FeedbackUnavailable

ROOT = Path(__file__).resolve().parents[1]
service = BookLabService(ROOT, Path(os.environ.get("BOOKLAB_DATA", ROOT / "data" / "booklab.json")))
app = FastAPI(title="AI Engineering Book Lab", version="0.1.0")
app.state.rate = defaultdict(deque)


def apply_public_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; font-src 'self'"
    return response


@app.middleware("http")
async def public_boundary(request: Request, call_next):
    raw = request.headers.get("content-length")
    if raw and (not raw.isdigit() or int(raw) > 65_536):
        return apply_public_headers(JSONResponse({"detail": "request body exceeds 64 KB"}, status_code=413))
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > 65_536:
            return apply_public_headers(JSONResponse({"detail": "request body exceeds 64 KB"}, status_code=413))
        chunks.append(chunk)
    request._body = b"".join(chunks)
    # Live feedback consumes a billable third-party resource.  The adapter also
    # limits each attempt, but attempts are anonymous and cheap to create, so
    # enforce a separate client-level budget here as well.
    is_live_feedback = request.url.path.endswith("/feedback/live")
    costly = request.url.path.endswith("/evaluations") or request.url.path.endswith("/hints") or request.url.path == "/api/v1/demo/reset"
    if costly or is_live_feedback:
        key = request.client.host if request.client else "unknown"
        now, bucket = time.monotonic(), app.state.rate[key]
        while bucket and bucket[0] < now - 60:
            bucket.popleft()
        limit = 5 if is_live_feedback else 30
        if len(bucket) >= limit:
            detail = "live feedback rate limit exceeded" if is_live_feedback else "demo rate limit exceeded"
            return apply_public_headers(JSONResponse({"detail": detail}, status_code=429))
        bucket.append(now)
    response = await call_next(request)
    return apply_public_headers(response)


class AttemptIn(BaseModel):
    lab_id: str
    prediction: str = Field(default="", max_length=1000)


class SourceIn(BaseModel):
    source: str = Field(max_length=32_000)


class LearningIn(BaseModel):
    explanation: str = Field(max_length=2000)
    transfer_answer: str = Field(max_length=500)


class ResetIn(BaseModel):
    attempt_id: str | None = None


def call(fn, *args):
    try:
        return fn(*args)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "deterministic", "execution": "seeded_only" if service.hosted_seeded_only else "fixed_lab_local"}


@app.get("/api/v1/labs")
def labs():
    return [x.public() for x in service.registry.all()]


@app.get("/api/v1/labs/{lab_id}")
def lab(lab_id: str):
    return call(service.registry.get, lab_id).public(include_workspace=True)


@app.get("/api/v1/labs/{lab_id}/demo-repair")
def demo_repair(lab_id: str):
    call(service.registry.get, lab_id)
    path = (ROOT / "labs" / lab_id / "seeds" / "passing.py").resolve()
    seed_root = (ROOT / "labs" / lab_id / "seeds").resolve()
    if path.parent != seed_root or not path.is_file():
        raise HTTPException(404, "demo repair unavailable")
    return {"source": path.read_text(encoding="utf-8"), "disclosure": "Prepared learner repair for the resettable judge path."}


@app.post("/api/v1/attempts", status_code=201)
def create_attempt(body: AttemptIn):
    return call(service.create_attempt, body.lab_id, body.prediction)


@app.get("/api/v1/attempts/{attempt_id}/files")
def files(attempt_id: str):
    attempt = call(service._attempt, attempt_id)
    return {"files": [{"path": "solution.py", "content": attempt.source, "editable": True}]}


@app.put("/api/v1/attempts/{attempt_id}/files/solution.py")
def save(attempt_id: str, body: SourceIn):
    return call(service.save_source, attempt_id, body.source)


@app.post("/api/v1/attempts/{attempt_id}/evaluations", status_code=201)
def evaluate(attempt_id: str):
    return call(service.evaluate, attempt_id)


@app.get("/api/v1/evaluations/{evaluation_id}")
def evaluation(evaluation_id: str):
    return call(service.evaluation, evaluation_id).dict()


@app.post("/api/v1/attempts/{attempt_id}/feedback")
def feedback(attempt_id: str):
    return call(service.feedback, attempt_id, False)


@app.post("/api/v1/attempts/{attempt_id}/feedback/live")
def live_feedback(attempt_id: str):
    try:
        return service.live_feedback(attempt_id)
    except FeedbackUnavailable as exc:
        raise HTTPException(503, str(exc)) from None
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from None
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@app.post("/api/v1/attempts/{attempt_id}/hints")
def hint(attempt_id: str):
    return call(service.feedback, attempt_id, True)


@app.get("/api/v1/attempts/{attempt_id}/mastery")
def mastery(attempt_id: str):
    return call(service.mastery, attempt_id)


@app.post("/api/v1/attempts/{attempt_id}/learning")
def learning(attempt_id: str, body: LearningIn):
    return call(service.submit_learning, attempt_id, body.explanation, body.transfer_answer)


@app.get("/api/v1/pathways/recommendations")
def recommendations(attempt_id: str):
    return call(service.recommendations, attempt_id)


@app.get("/api/v1/instructor/analytics")
def analytics():
    return service.analytics()


@app.post("/api/v1/attempts/{attempt_id}/portfolio")
def portfolio(attempt_id: str):
    return call(service.portfolio, attempt_id)


@app.post("/api/v1/portfolio/verify")
def verify_portfolio(body: dict[str, Any]):
    return service.verify_portfolio(body)


@app.post("/api/v1/demo/reset")
def reset(body: ResetIn):
    if not body.attempt_id:
        return {"status": "no_active_attempt"}
    return call(service.reset_attempt, body.attempt_id)


app.mount("/assets", StaticFiles(directory=ROOT / "static"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    return FileResponse(ROOT / "static" / "index.html")
