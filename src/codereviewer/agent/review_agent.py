"""Main review agent. Orchestrates Claude tool-calling over PR context."""
from __future__ import annotations

from dataclasses import dataclass

from ..github.client import GitHubClient, PullRequest
from ..llm.claude_client import ClaudeClient
from ..parsing.ast_parser import ASTParser
from ..rag.pinecone_store import PineconeStore
from .prompts import SYSTEM_PROMPT
from .tools import build_impls, build_tools


@dataclass
class Finding:
    severity: str
    category: str
    location: str
    issue: str
    suggestion: str


class ReviewAgent:
    def __init__(
        self,
        gh: GitHubClient | None = None,
        claude: ClaudeClient | None = None,
        parser: ASTParser | None = None,
        rag: PineconeStore | None = None,
    ) -> None:
        self.gh = gh or GitHubClient()
        self.claude = claude or ClaudeClient()
        self.parser = parser or ASTParser()
        self.rag = rag

    def review(self, owner: str, repo: str, number: int) -> str:
        pr = self.gh.fetch_pr(owner, repo, number)
        user_msg = self._format_pr_context(pr)
        tools = build_tools()
        impls = build_impls(pr, owner, repo, self.gh, self.parser, self.rag)
        return self.claude.run_tool_loop(
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_msg}],
            tools=tools,
            tool_impls=impls,
        )

    @staticmethod
    def _format_pr_context(pr: PullRequest) -> str:
        lines = [f"PR #{pr.number}: {pr.title}", "", pr.body or "(no description)", "", "Changed files:"]
        for f in pr.files:
            lines.append(f"- {f.status}: {f.filename}")
        lines.append("\nDiff patches follow. Use tools to expand context as needed.\n")
        for f in pr.files:
            if f.patch:
                lines.append(f"### {f.filename}\n```diff\n{f.patch[:4000]}\n```")
        return "\n".join(lines)
