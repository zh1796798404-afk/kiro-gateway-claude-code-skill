# Verification Checklist

Use this checklist before declaring a Kiro Gateway + Claude Code setup complete.

- `curl http://127.0.0.1:9000/health` returns healthy JSON.
- `/v1/models` with `Authorization: Bearer <PROXY_API_KEY>` includes the desired model.
- `/v1/messages` with `x-api-key` returns a message using the desired model.
- `claude --bare -p --model <dash-name> '只回复 OK'` returns OK.
- If web search is required, debug logs include `ENABLE_TOOL_SEARCH` and gateway logs include native or emulated web_search handling.
- VS Code extension has been reloaded after settings changes.
- Existing provider settings were backed up before overwriting.
