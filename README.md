# LinkAgent

LinkAgent is a local-first automation project for discovering discussion-worthy software-engineering topics, drafting LinkedIn posts, routing them through email approval, and publishing approved posts.

## Current Status

The repository now includes a runnable CLI flow:

- `run-once`
  Discovers one topic, scores it, drafts a post, stores it in SQLite, and emails an approval request.
- `process-approvals`
  Polls the configured mailbox, parses reply decisions, and updates draft status.
- `publish-approved`
  Publishes approved drafts through the publisher layer. Keep `LINKAGENT_DRY_RUN_PUBLISH=true` until you have verified your browser session and selectors.

## Development

From the `linkagent/` directory, create a Python 3.12 environment, install the package in editable mode with development dependencies, and run the test suite:

```bash
python3.12 -m venv /tmp/linkagent-venv
source /tmp/linkagent-venv/bin/activate
PIP_INDEX_URL=https://pypi.org/simple python -m pip install -e .[dev]
PYTEST_ADDOPTS='-p no:cacheprovider' python -m pytest tests -q
```

## Configuration

Copy `.env.example` to `.env` and fill in:

- `LINKAGENT_DATABASE_URL`
- `LINKAGENT_OPENAI_API_KEY`
- `LINKAGENT_OPENAI_MODEL`
- `LINKAGENT_OPENAI_API_BASE`
- `LINKAGENT_OPENAI_JSON_MODE`
- `LINKAGENT_SMTP_*`
- `LINKAGENT_IMAP_*`
- `LINKAGENT_EMAIL_FROM`
- `LINKAGENT_EMAIL_TO`
- `LINKAGENT_TOPIC_FEED_URLS`

`LINKAGENT_TOPIC_FEED_URLS` must use JSON array syntax, for example:

```env
LINKAGENT_TOPIC_FEED_URLS=["hacker_news", "https://example.com/feed.xml"]
```

For local OpenAI-compatible servers such as Ollama or LM Studio, point LinkAgent at the local base URL and use either `auto` or `prompt_only` JSON mode:

```env
LINKAGENT_OPENAI_API_KEY=local
LINKAGENT_OPENAI_MODEL=qwen2.5:14b-instruct
LINKAGENT_OPENAI_API_BASE=http://localhost:11434/v1
LINKAGENT_OPENAI_JSON_MODE=auto
```

`LINKAGENT_OPENAI_JSON_MODE` supports:

- `auto`
  Try OpenAI `response_format` first, then fall back if the local server does not support it.
- `response_format`
  Require strict OpenAI JSON response mode.
- `prompt_only`
  Do not send `response_format`; rely on prompt instructions and JSON extraction instead.

## Running

Once `.env` is configured:

```bash
source /tmp/linkagent-venv/bin/activate
linkagent run-once
linkagent process-approvals
linkagent publish-approved
```

## Publishing Notes

- `publish-approved` uses Playwright-backed browser automation.
- Install a browser before first publish attempt:

```bash
playwright install chromium
```

- Use a persistent LinkedIn profile directory via `LINKAGENT_LINKEDIN_PROFILE_DIR`.
- Keep `LINKAGENT_DRY_RUN_PUBLISH=true` until you have verified the login session and posting flow.
