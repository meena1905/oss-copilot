# oss-copilot

> AI-powered open source contribution toolkit

## Quick Start

### GitHub Token

You need a GitHub personal access token with `repo` scope.

1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Select `repo` scope
4. Copy the token

### Configuration

```bash
oss-copilot init
# Enter your token and username when prompted
```

Or set environment variable:
```bash
export GITHUB_TOKEN=ghp_xxxxxxxxxxxx
```

### First Scan

```bash
oss-copilot scan --org NousResearch
```

### Fix an Issue

```bash
oss-copilot fix https://github.com/org/repo/issues/42
```

## Commands

| Command | Description |
|---------|-------------|
| `oss-copilot init` | Set up configuration |
| `oss-copilot scan` | Find tractable issues |
| `oss-copilot fix` | Generate AI fix for an issue |
| `oss-copilot contribute` | Full workflow: scan → fix → PR |
| `oss-copilot stats` | View contribution statistics |
| `oss-copilot dashboard` | Interactive terminal dashboard |

## Configuration File

Located at `~/.oss-copilot/config.yaml`:

```yaml
github:
  token: ghp_xxxxxxxxxxxx
  username: your-username

ai:
  provider: openai       # openai, anthropic, local
  model: gpt-4o-mini
  api_key: sk-xxxxxxxxxxxx

scanner:
  default_org: ""
  min_fixability_score: 40

workflow:
  work_dir: /tmp/oss-copilot-work
  auto_lint: true
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GITHUB_TOKEN` | GitHub personal access token |
| `OPENAI_API_KEY` | OpenAI API key |
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `OSS_COPILOT_CONFIG` | Custom config file path |

## Troubleshooting

### "No GitHub token configured"
Run `oss-copilot init` or set `GITHUB_TOKEN` env var.

### "Rate limit exceeded"
GitHub API has rate limits. Wait or use a token with higher limits.

### "AI call failed"
Check your AI API key in config or environment variables.
