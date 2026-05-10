# Kiro Gateway Claude Code Skill

Codex skill for setting up and troubleshooting Kiro Gateway as a local Anthropic/OpenAI-compatible reverse proxy for Claude Code, including Opus model mapping, VS Code Claude Code extension behavior, provider switching, and web_search support.

## Install

Copy this repository folder into your Codex skills directory:

```bash
git clone https://github.com/zh1796798404-afk/kiro-gateway-claude-code-skill.git ~/.codex/skills/kiro-gateway-claude-code
```

Then restart Codex so the skill is discovered.

## Contents

- `SKILL.md` — agent workflow and troubleshooting guide
- `scripts/write_claude_kiro_settings.py` — safely write Claude Code Kiro settings with backup
- `scripts/probe_kiro_gateway.py` — verify gateway health, models, messages, and optional web_search
- `references/checklist.md` — concise verification checklist
