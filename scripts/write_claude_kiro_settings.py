#!/usr/bin/env python3
"""Write Claude Code settings for local Kiro Gateway, preserving a timestamped backup."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
from typing import Any

SECRET_KEYS = {"ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY"}


def load_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:9000")
    parser.add_argument("--api-key", default="kiro-gateway-local-123")
    parser.add_argument("--opus-model", default="claude-opus-4-7")
    parser.add_argument("--sonnet-model", default="claude-sonnet-4-6")
    parser.add_argument("--settings", default=str(pathlib.Path.home() / ".claude" / "settings.json"))
    args = parser.parse_args()

    settings_path = pathlib.Path(args.settings).expanduser()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    if settings_path.exists():
        backup = settings_path.with_name(
            settings_path.name + ".bak-kiro-" + dt.datetime.now().strftime("%Y%m%d%H%M%S")
        )
        shutil.copy2(settings_path, backup)
    else:
        backup = None

    data = load_json(settings_path)
    env = data.setdefault("env", {})
    env.update(
        {
            "ANTHROPIC_AUTH_TOKEN": args.api_key,
            "ANTHROPIC_API_KEY": args.api_key,
            "ANTHROPIC_BASE_URL": args.base_url,
            "ANTHROPIC_MODEL": args.opus_model,
            "ANTHROPIC_DEFAULT_OPUS_MODEL": args.opus_model,
            "ANTHROPIC_DEFAULT_SONNET_MODEL": args.sonnet_model,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": args.sonnet_model,
            "CLAUDE_CODE_SUBAGENT_MODEL": args.sonnet_model,
            "CLAUDE_CODE_EFFORT_LEVEL": "max",
            "ENABLE_TOOL_SEARCH": "true",
        }
    )
    data["model"] = args.opus_model
    data["effortLevel"] = "max"
    settings_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    redacted = json.loads(json.dumps(data))
    for key in SECRET_KEYS:
        if key in redacted.get("env", {}):
            redacted["env"][key] = "***"
    print(json.dumps({"settings": str(settings_path), "backup": str(backup) if backup else None, "data": redacted}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
