from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path


class SnapshotError(ValueError):
    pass


class LocalSnapshotBroker:
    """Single-use, expiring, integrity-checked handoff to a no-credential runner.

    The hosted equivalent is a short-lived signed Cloud Storage GET URL passed in
    job metadata. The evaluator has no bucket IAM role and verifies the same hash
    and byte bound after download.
    """

    def __init__(self, directory: Path, secret: bytes | None = None, max_bytes: int = 32_000):
        self.directory = directory.resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.secret = secret or secrets.token_bytes(32)
        self.max_bytes = max_bytes
        self.consumed: set[str] = set()

    def stage(self, source: bytes, ttl_seconds: int = 60) -> str:
        if not source or len(source) > self.max_bytes:
            raise SnapshotError("snapshot size is outside the allowed range")
        nonce = secrets.token_hex(16)
        digest = hashlib.sha256(source).hexdigest()
        target = self.directory / f"{nonce}.snapshot"
        target.write_bytes(source)
        claims = {"nonce": nonce, "sha256": digest, "size": len(source), "exp": int(time.time()) + min(max(ttl_seconds, 1), 300)}
        payload = json.dumps(claims, sort_keys=True, separators=(",", ":")).encode()
        sig = hmac.new(self.secret, payload, hashlib.sha256).digest()
        payload_segment = base64.urlsafe_b64encode(payload).rstrip(b"=").decode()
        signature_segment = base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
        return f"{payload_segment}.{signature_segment}"

    def consume(self, token: str) -> tuple[bytes, str]:
        try:
            payload_segment, signature_segment = token.split(".", 1)
            payload = base64.urlsafe_b64decode(payload_segment + "=" * (-len(payload_segment) % 4))
            sig = base64.urlsafe_b64decode(signature_segment + "=" * (-len(signature_segment) % 4))
            claims = json.loads(payload)
        except Exception as exc:
            raise SnapshotError("invalid snapshot token") from exc
        expected_sig = hmac.new(self.secret, payload, hashlib.sha256).digest()
        if not hmac.compare_digest(sig, expected_sig):
            raise SnapshotError("invalid snapshot signature")
        nonce = str(claims.get("nonce", ""))
        if nonce in self.consumed:
            raise SnapshotError("snapshot token was already consumed")
        if len(nonce) != 32 or any(c not in "0123456789abcdef" for c in nonce):
            raise SnapshotError("invalid snapshot identity")
        target = (self.directory / f"{nonce}.snapshot").resolve()
        if target.parent != self.directory or not target.is_file() or target.is_symlink():
            raise SnapshotError("snapshot object is unavailable")
        if int(claims.get("exp", 0)) <= int(time.time()):
            target.unlink()
            raise SnapshotError("snapshot token expired")
        data = target.read_bytes()
        if len(data) != int(claims.get("size", -1)) or len(data) > self.max_bytes:
            raise SnapshotError("snapshot size verification failed")
        digest = hashlib.sha256(data).hexdigest()
        if not hmac.compare_digest(digest, str(claims.get("sha256", ""))):
            raise SnapshotError("snapshot integrity verification failed")
        self.consumed.add(nonce)
        target.unlink()
        return data, digest
