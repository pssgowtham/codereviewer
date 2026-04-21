"""CLI for local invocation."""
from __future__ import annotations

import click

from .agent.review_agent import ReviewAgent


@click.group()
def main() -> None:
    """CodeReviewer AI CLI."""


@main.command()
@click.option("--owner", required=True)
@click.option("--repo", required=True)
@click.option("--pr", required=True, type=int)
def review(owner: str, repo: str, pr: int) -> None:
    """Review a pull request and print the review body."""
    agent = ReviewAgent()
    click.echo(agent.review(owner, repo, pr))


@main.command()
def mcp() -> None:
    """Run the MCP stdio server."""
    from .mcp.server import run_server

    run_server()


if __name__ == "__main__":
    main()
