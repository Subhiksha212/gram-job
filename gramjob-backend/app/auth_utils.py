"""Password hashing and HMAC-SHA256 bearer token helpers (stdlib-only, zero extra deps)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

_DEFAULT_SECRET = "gramjob-local-dev-secret-change-in-production"
_TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 days


def _get_secret() -> bytes:
    return os.environ.get("GRAMJOB_SECRET_KEY", _DEFAULT_SECRET).encode("utf-8")


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    pw_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        pw_salt.encode("utf-8"),
        120_000,
    ).hex()
    return f"pbkdf2_sha256${pw_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2 hash in constant time."""
    if not stored_hash or not stored_hash.startswith("pbkdf2_sha256$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3:
        return False
    _, salt, expected_digest = parts
    candidate = hash_password(password, salt=salt).split("$")[2]
    return hmac.compare_digest(candidate, expected_digest)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(payload: dict[str, Any], ttl_seconds: int = _TOKEN_TTL_SECONDS) -> str:
    """Create a signed compact token."""
    body = dict(payload)
    body["exp"] = int(time.time()) + ttl_seconds
    raw = json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
    encoded = _b64url_encode(raw)
    sig = hmac.new(_get_secret(), encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64url_encode(sig)}"


def verify_access_token(token: str | None) -> dict[str, Any] | None:
    """Verify signature & expiry of a compact token; return payload dict or None."""
    if not token or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2:
        return None
    encoded, sig_b64 = parts
    expected_sig = _b64url_encode(
        hmac.new(_get_secret(), encoded.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        return None
    try:
        payload = json.loads(_b64url_decode(encoded).decode("utf-8"))
    except Exception:
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    return payload
