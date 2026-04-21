"""GPT-4o client used for secondary opinions and structured extraction."""
from __future__ import annotations

from typing import Any

from openai import OpenAI

from ..config import settings


class OpenAIClient:
    def __init__(self, model: str | None = None) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = model or settings.openai_model

    def complete(self, system: str, user: str, json_schema: dict[str, Any] | None = None) -> str:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if json_schema is not None:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "review", "schema": json_schema, "strict": True},
            }
        resp = self.client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""
