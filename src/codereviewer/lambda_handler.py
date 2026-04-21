"""AWS Lambda entrypoint for GitHub PR webhooks."""
from __future__ import annotations

import json
import logging
import time
from typing import Any

from .agent.review_agent import ReviewAgent
from .github.client import GitHubClient
from .github.webhook import parse_event, verify_signature
from .storage.dynamo import ReviewStateStore

log = logging.getLogger()
log.setLevel(logging.INFO)


def handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    body = event.get("body", "") or ""
    if event.get("isBase64Encoded"):
        import base64

        body_bytes = base64.b64decode(body)
    else:
        body_bytes = body.encode("utf-8")

    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not verify_signature(body_bytes, headers.get("x-hub-signature-256")):
        return _resp(401, {"error": "invalid signature"})

    evt = parse_event(body_bytes)
    if not evt["should_review"]:
        return _resp(200, {"skipped": evt["action"]})

    owner, repo, number, head_sha = evt["owner"], evt["repo"], evt["number"], evt["head_sha"]
    store = ReviewStateStore()
    if not store.mark_reviewed(owner, repo, number, head_sha):
        return _resp(200, {"skipped": "already reviewed", "sha": head_sha})

    t0 = time.time()
    agent = ReviewAgent()
    review_body = agent.review(owner, repo, number)
    GitHubClient().post_review(owner, repo, number, review_body)

    store.put(
        owner,
        repo,
        number,
        head_sha,
        {"status": "reviewed", "duration_ms": int((time.time() - t0) * 1000)},
    )
    return _resp(200, {"reviewed": True, "pr": number})


def _resp(code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {"statusCode": code, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}
