#!/usr/bin/env python3
"""Probe a Kiro Gateway instance for health, models, and optional message/web_search support."""
from __future__ import annotations

import argparse
import json
import urllib.request
from typing import Any


def request(url: str, *, method: str = "GET", headers: dict[str, str] | None = None, data: Any = None, timeout: int = 90) -> Any:
    body = None if data is None else json.dumps(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:9000")
    parser.add_argument("--api-key", default="kiro-gateway-local-123")
    parser.add_argument("--model", default="claude-opus-4.7")
    parser.add_argument("--web-search", action="store_true")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    auth = {"Authorization": f"Bearer {args.api_key}"}
    xkey = {"x-api-key": args.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}

    health = request(f"{base}/health")
    models = request(f"{base}/v1/models", headers=auth)
    ids = [item.get("id") for item in models.get("data", [])]
    payload: dict[str, Any] = {
        "model": args.model,
        "max_tokens": 64,
        "stream": False,
        "messages": [{"role": "user", "content": "只回复 OK"}],
    }
    if args.web_search:
        payload["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}]
        payload["messages"] = [{"role": "user", "content": "搜索一下今天北京天气，并用一句中文回答。"}]
    message = request(f"{base}/v1/messages", method="POST", headers=xkey, data=payload)
    result = {
        "health": health,
        "models": ids,
        "has_requested_model": args.model in ids,
        "message_type": message.get("type"),
        "message_model": message.get("model"),
        "content_types": [block.get("type") for block in message.get("content", []) if isinstance(block, dict)],
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
