---
name: kiro-gateway-claude-code
description: Use when setting up, updating, verifying, or troubleshooting Kiro Gateway as a local Anthropic/OpenAI-compatible reverse proxy for Claude Code, including Kiro/Kiro Pro credentials, Claude Opus model mapping, web_search/Web Fetch support, provider switching with DeepSeek/Kimi, VS Code Claude Code extension behavior, launchd/background startup, and common errors such as address already in use, missing models, beta query compatibility, or tool search disabled.
---

# Kiro Gateway Claude Code

## Overview

Set up Kiro Gateway as a local proxy so Claude Code can use models exposed by Kiro/Kiro Pro, then verify the actual chain end-to-end. Treat this as an integration task: gateway health is not enough; prove `/v1/models`, `/v1/messages`, Claude Code, and web search behavior.

## Safety Rules

- Do not modify unrelated local proxy/client configs such as AiMaMi unless the user explicitly asks.
- Never print real access tokens. Redact `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, Kiro refresh/access tokens, and GitHub tokens.
- Prefer `127.0.0.1` for local-only gateway binding.
- Preserve existing Claude Code provider settings by backing up `~/.claude/settings.json` before edits.
- Use the newest upstream `main` when web search/tool compatibility matters; release tags can lag required fixes.

## Workflow

### 1. Inspect the machine

Run quick discovery before changing anything:

```bash
python3 --version
claude --version
command -v git gh claude || true
find "$HOME/.aws/sso/cache" -maxdepth 1 -type f -name '*.json' -print 2>/dev/null
find "$HOME/Library/Application Support/Kiro" -maxdepth 5 -type f 2>/dev/null | head -100
```

Prefer Kiro credential sources in this order:

1. Kiro CLI SQLite: `~/.local/share/kiro-cli/data.sqlite3`
2. Kiro IDE token JSON: `~/.aws/sso/cache/kiro-auth-token.json`
3. Manual `REFRESH_TOKEN` only if the user provided it

### 2. Install or update Kiro Gateway

Use a stable workspace path and keep `.env` local:

```bash
WORK="$HOME/Documents/Codex/$(date +%F)/kiro-gateway"
mkdir -p "$(dirname "$WORK")"
if [ -d "$WORK/.git" ]; then
  cd "$WORK" && git fetch --tags --prune
else
  git clone https://github.com/jwadow/kiro-gateway.git "$WORK" && cd "$WORK"
fi
# Use main for latest Claude Code/web_search compatibility.
git switch main || git checkout main
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

If the user explicitly wants a release tag, use the tag, but warn that web_search support may require commits after `v2.3`.

### 3. Write `.env`

Example for Kiro IDE JSON:

```bash
cat > .env <<'EOF_ENV'
PROXY_API_KEY="kiro-gateway-local-123"
KIRO_CREDS_FILE="~/.aws/sso/cache/kiro-auth-token.json"
SERVER_HOST="127.0.0.1"
SERVER_PORT="9000"
LOG_LEVEL="INFO"
WEB_SEARCH_ENABLED="true"
EOF_ENV
chmod 600 .env
```

Example for Kiro CLI SQLite:

```env
PROXY_API_KEY="kiro-gateway-local-123"
KIRO_CLI_DB_FILE="~/.local/share/kiro-cli/data.sqlite3"
SQLITE_READONLY="false"
SERVER_HOST="127.0.0.1"
SERVER_PORT="9000"
WEB_SEARCH_ENABLED="true"
```

### 4. Start and verify gateway

Start in foreground while debugging:

```bash
cd "$WORK"
. .venv/bin/activate
python main.py --host 127.0.0.1 --port 9000
```

In another terminal verify:

```bash
curl -fsS http://127.0.0.1:9000/health
curl -fsS http://127.0.0.1:9000/v1/models \
  -H 'Authorization: Bearer kiro-gateway-local-123'
```

Model naming detail: Kiro often returns dot names such as `claude-opus-4.7`; Claude Code commonly uses dash names such as `claude-opus-4-7`. Kiro Gateway normalizes dash minor versions.

### 5. Configure Claude Code

Back up and edit `~/.claude/settings.json`:

```json
{
  "env": {
    "ANTHROPIC_AUTH_TOKEN": "kiro-gateway-local-123",
    "ANTHROPIC_API_KEY": "kiro-gateway-local-123",
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:9000",
    "ANTHROPIC_MODEL": "claude-opus-4-7",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "claude-opus-4-7",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "claude-sonnet-4-6",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "claude-sonnet-4-6",
    "CLAUDE_CODE_SUBAGENT_MODEL": "claude-sonnet-4-6",
    "CLAUDE_CODE_EFFORT_LEVEL": "max",
    "ENABLE_TOOL_SEARCH": "true"
  },
  "model": "claude-opus-4-7",
  "effortLevel": "max"
}
```

Why `ENABLE_TOOL_SEARCH=true`: Claude Code disables tool search automatically for non-first-party `ANTHROPIC_BASE_URL` unless explicitly enabled. Why use Sonnet as Haiku default: some small/Haiku model paths do not support `tool_reference` blocks.

### 6. Verify Claude Code end-to-end

Do not claim success until all relevant checks pass:

```bash
claude --bare -p --model claude-opus-4-7 '只回复 OK'
```

For web search, run Claude Code with a debug file and inspect both output and gateway logs:

```bash
claude --bare -p --model claude-opus-4-7 \
  --debug-file /tmp/claude-kiro-websearch-debug.log \
  '请搜索一下今天北京天气，然后用一句中文回答。'
rg -n 'ENABLE_TOOL_SEARCH|ToolSearch|web_search|/v1/messages' /tmp/claude-kiro-websearch-debug.log
```

Gateway success evidence includes either:

- `Detected native Anthropic web_search (Path A), routing to MCP API`, or
- `Intercepted web_search tool call (Path B - MCP emulation)`

### 7. VS Code Claude Code extension

The VS Code extension normally reads `~/.claude/settings.json`. After changing provider settings, instruct the user to run `Developer: Reload Window` or restart VS Code. If the terminal Claude works but the extension does not, compare extension session logs and confirm the extension restarted after settings changed.

## Provider Switching

`cc switch`, DeepSeek, Kimi, and similar switchers usually overwrite Claude Code provider env vars. This is expected and safe. To make switching easy, create a helper that restores the Kiro settings:

```bash
cat > "$HOME/.local/bin/claude-use-kiro" <<'EOF_SH'
#!/bin/zsh
set -euo pipefail
python3 <<'PY'
import json, pathlib, shutil, datetime
p=pathlib.Path.home()/'.claude/settings.json'
p.parent.mkdir(parents=True, exist_ok=True)
if p.exists():
    shutil.copy2(p, p.with_name(p.name + '.bak-before-claude-use-kiro-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S')))
data=json.load(open(p)) if p.exists() else {}
env=data.setdefault('env', {})
env.update({
    'ANTHROPIC_AUTH_TOKEN': 'kiro-gateway-local-123',
    'ANTHROPIC_API_KEY': 'kiro-gateway-local-123',
    'ANTHROPIC_BASE_URL': 'http://127.0.0.1:9000',
    'ANTHROPIC_MODEL': 'claude-opus-4-7',
    'ANTHROPIC_DEFAULT_OPUS_MODEL': 'claude-opus-4-7',
    'ANTHROPIC_DEFAULT_SONNET_MODEL': 'claude-sonnet-4-6',
    'ANTHROPIC_DEFAULT_HAIKU_MODEL': 'claude-sonnet-4-6',
    'CLAUDE_CODE_SUBAGENT_MODEL': 'claude-sonnet-4-6',
    'CLAUDE_CODE_EFFORT_LEVEL': 'max',
    'ENABLE_TOOL_SEARCH': 'true',
})
data['model']='claude-opus-4-7'
data['effortLevel']='max'
p.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n')
print('已切回 Kiro Gateway / Opus 4.7 ✅')
PY
EOF_SH
chmod +x "$HOME/.local/bin/claude-use-kiro"
```

## Local Service Helpers

Use foreground start while debugging. For daily use, helper scripts are enough:

```bash
cat > "$HOME/.local/bin/kiro-gateway-status" <<'EOF_SH'
#!/bin/zsh
if lsof -nP -iTCP:9000 -sTCP:LISTEN >/tmp/kiro-gateway-lsof.$$ 2>/dev/null; then
  echo "Kiro Gateway: 正在运行 ✅"
  cat /tmp/kiro-gateway-lsof.$$
  curl -fsS http://127.0.0.1:9000/health 2>/dev/null || true
  echo
else
  echo "Kiro Gateway: 没有运行 ⛔"
fi
rm -f /tmp/kiro-gateway-lsof.$$
EOF_SH
chmod +x "$HOME/.local/bin/kiro-gateway-status"
```

For `address already in use`, do not start another gateway; verify the existing one with `kiro-gateway-status`. Stop with:

```bash
lsof -ti tcp:9000 -sTCP:LISTEN | xargs kill
```

## Common Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `address already in use ('127.0.0.1', 9000)` | Gateway already running | Use existing gateway or kill listener on port 9000 |
| `/v1/models` lacks Opus | Kiro account tier/model availability or stale gateway | Confirm in Kiro, update gateway, restart |
| Claude Code says model unavailable | Dash/dot mismatch or account lacks model | Try `claude-opus-4-7` in Claude Code; verify `claude-opus-4.7` in `/v1/models` |
| Web search not used | Missing post-v2.3 code or `ENABLE_TOOL_SEARCH` disabled | Update to upstream `main`, set `ENABLE_TOOL_SEARCH=true`, restart VS Code |
| Logs show `ToolSearch disabled... non-first-party host` | Claude Code safety default for proxy URLs | Set `ENABLE_TOOL_SEARCH=true` |
| VS Code plugin ignores changes | Extension process cached settings | `Developer: Reload Window` or restart VS Code |
| `Auth conflict` | Claude Code using env key instead of official login | Expected for proxy usage |

## Capability Expectations

Be precise with users: model quality can be Opus-level, but the API behavior is not identical to official Anthropic. The chain is `Claude Code → Kiro Gateway → Kiro/Amazon Q → Claude model`. Official billing/org metrics, some beta features, and exact web-search ranking/format may differ.
