import hashlib
import hmac
import json
from unittest.mock import patch

from codereviewer.github import webhook


def test_verify_signature_valid():
    with patch.object(webhook.settings, "webhook_secret", "s3cret"):
        payload = b'{"action":"opened"}'
        sig = "sha256=" + hmac.new(b"s3cret", payload, hashlib.sha256).hexdigest()
        assert webhook.verify_signature(payload, sig) is True


def test_verify_signature_bad():
    with patch.object(webhook.settings, "webhook_secret", "s3cret"):
        assert webhook.verify_signature(b"x", "sha256=deadbeef") is False


def test_parse_event_opens_pr():
    body = json.dumps(
        {
            "action": "opened",
            "pull_request": {"number": 5, "head": {"sha": "abc"}},
            "repository": {"name": "r", "owner": {"login": "o"}},
        }
    ).encode()
    evt = webhook.parse_event(body)
    assert evt["should_review"] is True
    assert evt["owner"] == "o"
    assert evt["number"] == 5
