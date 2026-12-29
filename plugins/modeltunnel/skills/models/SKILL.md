---
name: models
description: Delegate sub-tasks to, compare answers with, or get a second opinion from 30+ frontier AI models (GPT, Gemini, DeepSeek, GLM, Kimi, Qwen) and check live pricing, balance, or usage via the ModelTunnel OAuth 2.1 MCP server. Use when the user asks to cross-check work with another model family, inspect ModelTunnel model prices, or check account balance and usage.
---

# ModelTunnel Multi-Model Delegation

Use the bundled **`modeltunnel` OAuth 2.1 MCP tools** directly:

- `list_models` — inspect live model IDs, providers, context windows, capabilities, and pricing per 1M tokens
- `chat` — delegate a focused prompt to any ModelTunnel model (or `auto`)
- `get_balance` — check remaining balance (USD) and plan
- `get_usage` — inspect spend and token usage by model over the last N days

## Recommended Workflows

1. **Second opinion / code review cross-check**: Send the problem statement and proposed solution to a different model family via `chat`, asking it to list concrete flaws or edge cases only. Report agreements and disagreements explicitly instead of silently overwriting your answer.
2. **Check live catalog before picking**: Call `list_models` rather than guessing model IDs or prices, since model lineups and pricing update regularly.
3. **Budget visibility**: Call `get_balance` before running large batches of `chat` calls, and summarize the estimated spend for the user.

## Safety & Privacy

- Never send secrets, API keys, credentials, or private user data to an external model unless the user has explicitly consented.
- Do not embed credentials in prompts or files; rely on ModelTunnel's OAuth 2.1 MCP authentication.
