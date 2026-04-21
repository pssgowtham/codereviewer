"""Tool definitions (Anthropic schema) + implementations for the review agent."""
from __future__ import annotations

import re
from typing import Any, Callable

from ..github.client import GitHubClient, PullRequest
from ..parsing.ast_parser import ASTParser
from ..rag.pinecone_store import PineconeStore


def build_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "read_file",
            "description": "Read the full contents of a file at the PR head SHA.",
            "input_schema": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
        {
            "name": "grep_repo",
            "description": "Case-sensitive regex search across PR files. Returns matching lines with file:line.",
            "input_schema": {
                "type": "object",
                "properties": {"pattern": {"type": "string"}, "max_results": {"type": "integer"}},
                "required": ["pattern"],
            },
        },
        {
            "name": "ast_symbols",
            "description": "List functions, classes, and imports in a file via Tree-sitter.",
            "input_schema": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
        {
            "name": "search_repo_history",
            "description": "Retrieve repo-convention snippets (prior reviews, style rules, incidents) via RAG.",
            "input_schema": {
                "type": "object",
                "properties": {"query": {"type": "string"}, "top_k": {"type": "integer"}},
                "required": ["query"],
            },
        },
    ]


def build_impls(
    pr: PullRequest,
    owner: str,
    repo: str,
    gh: GitHubClient,
    parser: ASTParser,
    rag: PineconeStore | None,
) -> dict[str, Callable[..., Any]]:
    file_index = {f.filename: f for f in pr.files}

    def read_file(path: str) -> str:
        f = file_index.get(path)
        if f and f.content is not None:
            return f.content
        fetched = gh.get_file(owner, repo, path, pr.head_sha)
        return fetched if fetched is not None else f"file not found: {path}"

    def grep_repo(pattern: str, max_results: int = 50) -> str:
        try:
            rx = re.compile(pattern)
        except re.error as e:
            return f"invalid regex: {e}"
        hits: list[str] = []
        for f in pr.files:
            if not f.content:
                continue
            for i, line in enumerate(f.content.splitlines(), 1):
                if rx.search(line):
                    hits.append(f"{f.filename}:{i}: {line}")
                    if len(hits) >= max_results:
                        return "\n".join(hits)
        return "\n".join(hits) or "no matches"

    def ast_symbols(path: str) -> str:
        content = read_file(path)
        if content.startswith("file not found"):
            return content
        result = parser.parse(path, content.encode("utf-8"))
        if result is None:
            return f"no parser for {path}"
        lines = [f"language: {result.language}"]
        lines += [f"import: {imp}" for imp in result.imports[:20]]
        lines += [f"{s.kind} {s.name} L{s.start_line}-{s.end_line}" for s in result.symbols]
        return "\n".join(lines)

    def search_repo_history(query: str, top_k: int = 5) -> str:
        if rag is None:
            return "rag disabled"
        chunks = rag.query(query, top_k=top_k)
        return "\n---\n".join(f"[score={c.score:.2f}] {c.text}" for c in chunks) or "no results"

    return {
        "read_file": read_file,
        "grep_repo": grep_repo,
        "ast_symbols": ast_symbols,
        "search_repo_history": search_repo_history,
    }
