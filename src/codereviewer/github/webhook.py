"""GitHub webhook signature verification and event parsing."""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

from ..config import settings


def verify_signature(payload: bytes, signature_header: str | None) -> bool:
    if not settings.webhook_secret or not signature_header:
        return False
    if not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(
        settings.webhook_secret.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.split("=", 1)[1])


def parse_event(payload: bytes) -> dict[str, Any]:
    data = json.loads(payload)
    action = data.get("action")
    pr = data.get("pull_request") or {}
    repo = data.get("repository") or {}
    return {
        "action": action,
        "owner": (repo.get("owner") or {}).get("login"),
        "repo": repo.get("name"),
        "number": pr.get("number"),
        "head_sha": (pr.get("head") or {}).get("sha"),
        "should_review": action in {"opened", "synchronize", "reopened"},
    }
