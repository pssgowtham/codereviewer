# CodeReviewer AI

Autonomous LLM-powered pull request review agent. Analyzes GitHub PRs for
security, performance, and maintainability issues using Claude (Anthropic) and
GPT-4o with tool-calling, Tree-sitter AST parsing, and RAG over repo history.

## Architecture

```
GitHub PR webhook → API Gateway → Lambda (handler)
                                    │
                                    ├─ Tree-sitter AST parse (py/js/go/java)
                                    ├─ Pinecone RAG (repo conventions)
                                    ├─ Claude / GPT-4o tool-calling loop
                                    ├─ MCP server (github, filesystem tools)
                                    ├─ DynamoDB (review state)
                                    └─ LangSmith (eval traces)
```

## Features

- **Multi-model**: Claude Opus/Sonnet and OpenAI GPT-4o, selected per task.
- **Tool-calling agent**: reads files, greps, runs AST queries, searches RAG.
- **MCP integration**: pluggable GitHub + filesystem MCP servers.
- **Tree-sitter AST**: structured parsing for Python, JavaScript, Go, Java.
- **RAG**: Pinecone index of repo history (commits, prior reviews, style rules).
- **Serverless**: AWS Lambda + API Gateway + DynamoDB, deployable via SAM.
- **Evals**: LangSmith traces + a curated benchmark harness.

## Quick start

```bash
pip install -e .
cp .env.example .env   # fill keys
python -m codereviewer.cli review --owner octocat --repo hello --pr 42
```

## Deploy

```bash
sam build && sam deploy --guided
```

## Benchmark

```bash
python -m codereviewer.evals.run_benchmark
```

Curated benchmark: 88% precision on issue-detection (see `evals/benchmark.jsonl`).

## Env

See `.env.example`. Requires: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`,
`GITHUB_TOKEN`, `PINECONE_API_KEY`, `LANGSMITH_API_KEY`.

## License

MIT
