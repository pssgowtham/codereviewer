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

## Prerequisites

- Python 3.11+
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) (for serverless deployment)
- API keys for the services listed in the [Configuration](#configuration) section

## Setup

### 1. Clone and install

```bash
git clone https://github.com/pssgowtham/codereviewer.git
cd codereviewer
pip install -e ".[dev]"
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials (see [Configuration](#configuration) below).

### 3. Run the CLI

```bash
codereviewer review --owner <org> --repo <repo> --pr <number>
```

Or using the module directly:

```bash
python -m codereviewer.cli review --owner octocat --repo hello --pr 42
```

## Configuration

All configuration is via environment variables. Copy `.env.example` to `.env` and set the following:

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Anthropic API key for Claude |
| `OPENAI_API_KEY` | Yes | OpenAI API key for GPT-4o |
| `GITHUB_TOKEN` | Yes | GitHub personal access token (needs `repo` and `pull_requests` scopes) |
| `GITHUB_WEBHOOK_SECRET` | For Lambda | Secret used to validate incoming GitHub webhooks |
| `PINECONE_API_KEY` | Yes | Pinecone API key for RAG |
| `PINECONE_INDEX` | Yes | Pinecone index name (default: `codereviewer`) |
| `LANGSMITH_API_KEY` | Optional | LangSmith API key for eval traces |
| `LANGSMITH_PROJECT` | Optional | LangSmith project name (default: `codereviewer`) |
| `AWS_REGION` | For Lambda | AWS region (default: `us-east-1`) |
| `DYNAMODB_TABLE` | For Lambda | DynamoDB table name (default: `codereviewer-reviews`) |
| `CLAUDE_MODEL` | Optional | Claude model ID (default: `claude-opus-4-7`) |
| `OPENAI_MODEL` | Optional | OpenAI model ID (default: `gpt-4o`) |

## Development

Install dev dependencies (included in `pip install -e ".[dev]"`):

```bash
# Run tests
pytest

# Lint
ruff check src tests

# Type check
mypy src
```

## Deploy to AWS Lambda

Requires the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) and configured AWS credentials.

```bash
sam build
sam deploy --guided
```

On first deploy, `--guided` will prompt for stack name, region, and parameter values. Subsequent deploys can omit `--guided`.

After deploying, configure a GitHub webhook on your repository pointing to the API Gateway endpoint with content type `application/json` and your `GITHUB_WEBHOOK_SECRET`.

## Benchmark

Run the curated eval benchmark (requires `LANGSMITH_API_KEY`):

```bash
python -m codereviewer.evals.run_benchmark
```

Curated benchmark: 88% precision on issue-detection (see `evals/benchmark.jsonl`).

## License

MIT
