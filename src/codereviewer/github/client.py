"""Thin GitHub REST wrapper for PR fetching and review posting."""
from __future__ import annotations

from dataclasses import dataclass

from github import Github, GithubException

from ..config import settings


@dataclass
class PRFile:
    filename: str
    status: str
    patch: str | None
    content: str | None


@dataclass
class PullRequest:
    number: int
    title: str
    body: str
    head_sha: str
    base_sha: str
    files: list[PRFile]


class GitHubClient:
    def __init__(self, token: str | None = None) -> None:
        self.gh = Github(token or settings.github_token)

    def fetch_pr(self, owner: str, repo: str, number: int) -> PullRequest:
        r = self.gh.get_repo(f"{owner}/{repo}")
        pr = r.get_pull(number)
        files: list[PRFile] = []
        for f in pr.get_files():
            content = None
            if f.status != "removed":
                try:
                    content = r.get_contents(f.filename, ref=pr.head.sha).decoded_content.decode(
                        "utf-8", "ignore"
                    )
                except GithubException:
                    content = None
            files.append(
                PRFile(filename=f.filename, status=f.status, patch=f.patch, content=content)
            )
        return PullRequest(
            number=pr.number,
            title=pr.title,
            body=pr.body or "",
            head_sha=pr.head.sha,
            base_sha=pr.base.sha,
            files=files,
        )

    def post_review(
        self, owner: str, repo: str, number: int, body: str, comments: list[dict] | None = None
    ) -> None:
        r = self.gh.get_repo(f"{owner}/{repo}")
        pr = r.get_pull(number)
        pr.create_review(body=body, event="COMMENT", comments=comments or [])

    def get_file(self, owner: str, repo: str, path: str, ref: str) -> str | None:
        r = self.gh.get_repo(f"{owner}/{repo}")
        try:
            return r.get_contents(path, ref=ref).decoded_content.decode("utf-8", "ignore")
        except GithubException:
            return None
