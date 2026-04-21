"""DynamoDB-backed review state store.

Key schema:
  PK = "{owner}/{repo}#{pr}"  SK = head_sha
  Attributes: status, findings (list), updated_at, duration_ms
"""
from __future__ import annotations

import time
from typing import Any

import boto3
from botocore.exceptions import ClientError

from ..config import settings


class ReviewStateStore:
    def __init__(self, table: str | None = None) -> None:
        self.table_name = table or settings.dynamodb_table
        self.ddb = boto3.resource("dynamodb", region_name=settings.aws_region)
        self.table = self.ddb.Table(self.table_name)

    def _key(self, owner: str, repo: str, pr: int) -> str:
        return f"{owner}/{repo}#{pr}"

    def get(self, owner: str, repo: str, pr: int, head_sha: str) -> dict[str, Any] | None:
        try:
            r = self.table.get_item(Key={"pk": self._key(owner, repo, pr), "sk": head_sha})
        except ClientError:
            return None
        return r.get("Item")

    def put(self, owner: str, repo: str, pr: int, head_sha: str, state: dict[str, Any]) -> None:
        item = {
            "pk": self._key(owner, repo, pr),
            "sk": head_sha,
            "updated_at": int(time.time()),
            **state,
        }
        self.table.put_item(Item=item)

    def mark_reviewed(self, owner: str, repo: str, pr: int, head_sha: str) -> bool:
        """Returns True if this (pr, sha) was newly marked; False if already reviewed."""
        existing = self.get(owner, repo, pr, head_sha)
        if existing and existing.get("status") == "reviewed":
            return False
        self.put(owner, repo, pr, head_sha, {"status": "reviewed"})
        return True
