"""Pinecone-backed retrieval over repo history.

Indexed content: prior PR reviews, commit messages bundled with their diff
summaries, style-guide excerpts, and past incidents. Queried by the agent to
ground suggestions in repo-specific conventions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openai import OpenAI
from pinecone import Pinecone, ServerlessSpec

from ..config import settings

_EMBED_MODEL = "text-embedding-3-small"
_EMBED_DIM = 1536


@dataclass
class RetrievedChunk:
    text: str
    score: float
    metadata: dict[str, Any]


class PineconeStore:
    def __init__(self, index_name: str | None = None) -> None:
        self.index_name = index_name or settings.pinecone_index
        self.pc = Pinecone(api_key=settings.pinecone_api_key)
        self.openai = OpenAI(api_key=settings.openai_api_key)
        self._ensure_index()
        self.index = self.pc.Index(self.index_name)

    def _ensure_index(self) -> None:
        existing = {i["name"] for i in self.pc.list_indexes()}
        if self.index_name not in existing:
            self.pc.create_index(
                name=self.index_name,
                dimension=_EMBED_DIM,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        resp = self.openai.embeddings.create(model=_EMBED_MODEL, input=texts)
        return [d.embedding for d in resp.data]

    def upsert(self, items: list[dict[str, Any]]) -> None:
        """items: [{id, text, metadata}]"""
        vectors = self._embed([i["text"] for i in items])
        self.index.upsert(
            vectors=[
                {"id": item["id"], "values": vec, "metadata": {**item.get("metadata", {}), "text": item["text"]}}
                for item, vec in zip(items, vectors)
            ]
        )

    def query(self, text: str, top_k: int = 5, namespace: str = "") -> list[RetrievedChunk]:
        vec = self._embed([text])[0]
        res = self.index.query(vector=vec, top_k=top_k, include_metadata=True, namespace=namespace)
        out: list[RetrievedChunk] = []
        for match in res.get("matches", []):
            md = match.get("metadata", {}) or {}
            out.append(RetrievedChunk(text=md.get("text", ""), score=match.get("score", 0.0), metadata=md))
        return out
