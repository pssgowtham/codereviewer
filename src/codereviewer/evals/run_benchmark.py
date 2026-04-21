"""Run the curated issue-detection benchmark and log traces to LangSmith.

Benchmark format (JSONL, one case per line):
  {"id": "...", "owner": "...", "repo": "...", "pr": 123, "expected_categories": ["security"]}

Metric: precision = (# cases where agent flagged >=1 expected category) / (# cases).
Target: 88% on the curated set.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from langsmith import Client as LangSmithClient

from ..agent.review_agent import ReviewAgent
from ..config import settings

BENCHMARK = Path(__file__).parent.parent.parent.parent / "evals" / "benchmark.jsonl"


def run() -> None:
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    ls = LangSmithClient()

    cases = [json.loads(l) for l in BENCHMARK.read_text().splitlines() if l.strip()]
    agent = ReviewAgent()
    hits = 0
    for c in cases:
        review = agent.review(c["owner"], c["repo"], c["pr"])
        text = review.lower()
        if any(cat in text for cat in c["expected_categories"]):
            hits += 1
        ls.create_run(
            name="benchmark_case",
            run_type="chain",
            inputs={"case_id": c["id"]},
            outputs={"review": review},
            project_name=settings.langsmith_project,
        )

    precision = hits / max(len(cases), 1)
    print(f"precision: {precision:.2%} ({hits}/{len(cases)})")


if __name__ == "__main__":
    run()
