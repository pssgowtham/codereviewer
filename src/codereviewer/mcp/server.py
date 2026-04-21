"""MCP server exposing review tools (read_file, grep, ast, rag) over stdio.

Lets external LLM clients (Claude Desktop, other agents) call our tool stack
without the Lambda wrapper. Thin adapter over the same impls used in-process.
"""
from __future__ import annotations

import asyncio

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from ..github.client import GitHubClient
from ..parsing.ast_parser import ASTParser
from ..rag.pinecone_store import PineconeStore


def _build_server() -> Server:
    server: Server = Server("codereviewer")
    parser = ASTParser()
    gh = GitHubClient()
    rag: PineconeStore | None
    try:
        rag = PineconeStore()
    except Exception:
        rag = None

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(
                name="ast_symbols",
                description="Tree-sitter symbol listing for a file path (pass raw source).",
                inputSchema={
                    "type": "object",
                    "properties": {"path": {"type": "string"}, "source": {"type": "string"}},
                    "required": ["path", "source"],
                },
            ),
            Tool(
                name="search_repo_history",
                description="RAG over repo history (prior reviews, conventions).",
                inputSchema={
                    "type": "object",
                    "properties": {"query": {"type": "string"}, "top_k": {"type": "integer"}},
                    "required": ["query"],
                },
            ),
            Tool(
                name="fetch_github_file",
                description="Fetch a file from GitHub at a given ref.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "owner": {"type": "string"},
                        "repo": {"type": "string"},
                        "path": {"type": "string"},
                        "ref": {"type": "string"},
                    },
                    "required": ["owner", "repo", "path", "ref"],
                },
            ),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list[TextContent]:
        if name == "ast_symbols":
            result = parser.parse(arguments["path"], arguments["source"].encode("utf-8"))
            if result is None:
                text = f"no parser for {arguments['path']}"
            else:
                text = "\n".join(
                    [f"language: {result.language}"]
                    + [f"import: {i}" for i in result.imports]
                    + [f"{s.kind} {s.name} L{s.start_line}-{s.end_line}" for s in result.symbols]
                )
            return [TextContent(type="text", text=text)]

        if name == "search_repo_history":
            if rag is None:
                return [TextContent(type="text", text="rag unavailable")]
            chunks = rag.query(arguments["query"], top_k=arguments.get("top_k", 5))
            return [
                TextContent(
                    type="text",
                    text="\n---\n".join(f"[{c.score:.2f}] {c.text}" for c in chunks),
                )
            ]

        if name == "fetch_github_file":
            content = gh.get_file(
                arguments["owner"], arguments["repo"], arguments["path"], arguments["ref"]
            )
            return [TextContent(type="text", text=content or "not found")]

        return [TextContent(type="text", text=f"unknown tool: {name}")]

    return server


def run_server() -> None:
    async def _main() -> None:
        server = _build_server()
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    asyncio.run(_main())


if __name__ == "__main__":
    run_server()
