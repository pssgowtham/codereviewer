"""Claude tool-calling client. Wraps Anthropic messages API with a tool loop."""
from __future__ import annotations

from typing import Any, Callable

import anthropic

from ..config import settings


class ClaudeClient:
    def __init__(self, model: str | None = None) -> None:
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = model or settings.claude_model

    def run_tool_loop(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_impls: dict[str, Callable[..., Any]],
        max_iters: int = 12,
    ) -> str:
        """Run an agentic tool-calling loop until the model returns a final answer."""
        for _ in range(max_iters):
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=system,
                tools=tools,
                messages=messages,
            )
            if resp.stop_reason != "tool_use":
                return "".join(b.text for b in resp.content if b.type == "text")

            messages.append({"role": "assistant", "content": resp.content})
            tool_results = []
            for block in resp.content:
                if block.type != "tool_use":
                    continue
                fn = tool_impls.get(block.name)
                try:
                    result = fn(**block.input) if fn else f"unknown tool {block.name}"
                except Exception as e:  # surface tool errors back to the model
                    result = f"tool error: {e}"
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": str(result)}
                )
            messages.append({"role": "user", "content": tool_results})

        return "max iterations reached"
