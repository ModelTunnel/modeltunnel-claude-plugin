# ModelTunnel Claude Code Plugin

Official open-source Claude Code plugin and skills for the [ModelTunnel](https://modeltunnel.ai) OAuth 2.1 MCP server — giving Claude Code native image generation & editing (**Seedream 5.0/5.5**), video generation (**Seedance 2.0 Mini/Fast**, **Veo 3.1**), and multi-model delegation across 30+ frontier models (**GPT**, **Gemini**, **DeepSeek**, **GLM**, **Qwen**, **Kimi**).

- **Endpoint**: `https://modeltunnel.ai/mcp` (Streamable HTTP)
- **Auth**: OAuth 2.1 (zero-key sign-in) or `MODELTUNNEL_API_KEY` env var for headless scripts
- **Claude Connector Guide**: <https://modeltunnel.ai/claude-connector>
- **Models & Live Pricing**: <https://modeltunnel.ai/models>

## Install in Claude Code (2 Commands)

```bash
claude plugin marketplace add ModelTunnel/modeltunnel-claude-plugin
claude plugin install modeltunnel@modeltunnel
```

Run `/reload-plugins` (or restart Claude Code) if you already have a session open, then authenticate via OAuth 2.1 when prompted.

### Local Validation / Testing

```bash
git clone https://github.com/ModelTunnel/modeltunnel-claude-plugin.git
claude plugin validate ./modeltunnel-claude-plugin
claude --plugin-dir ./modeltunnel-claude-plugin/plugins/modeltunnel
```

### Direct MCP Setup (Without Plugin Skills)

```bash
claude mcp add --transport http modeltunnel https://modeltunnel.ai/mcp
```

## What's Included

### Bundled OAuth 2.1 MCP Server (`plugins/modeltunnel/.mcp.json`)

| Tool | Purpose |
| --- | --- |
| `generate_image` | Generate watermark-free images (`dola-seedream-5-0-flash-260915` default) |
| `edit_image` | Edit or restyle existing image URLs (Seedream 5.5 / 5.0 / GPT Image) |
| `generate_video` | Start async video tasks (Seedance 2.0 Mini/Fast, Veo 3.1, Sora) |
| `get_video_status` | Poll async video task status and retrieve finished video URL |
| `chat` | Send prompts to any ModelTunnel model (or `auto`) |
| `list_models` | List live models, capabilities, context windows, and pricing |
| `get_balance` | Check current USD balance and plan |
| `get_usage` | Inspect spend and token counts by model |

### Skills

| Skill | Description |
| --- | --- |
| `modeltunnel:media` | Cost-guarded workflow for Seedream image gen/edit and Seedance/Veo async video generation, plus optional stdlib-only Python helper CLI (`scripts/generate_media.py`) with `--dry-run` and `--max-cost-usd`. |
| `modeltunnel:models` | Delegate sub-tasks, cross-check answers with another model family, and inspect live pricing/balance/usage via MCP. |

## Security & Permissions Transparency

- **Network access**: Outbound HTTPS requests go **only** to `https://modeltunnel.ai` (configured in `plugins/modeltunnel/.mcp.json` and the optional Python helper).
- **Zero hardcoded credentials**: No API keys or secrets are stored anywhere in the repository. Interactive usage relies on OAuth 2.1; the optional CLI helper reads `MODELTUNNEL_API_KEY` from the process environment only.
- **Zero external dependencies**: `generate_media.py` uses Python 3's standard library only and supports `--dry-run` (no network, no API key) and `--max-cost-usd` pre-flight caps.
- **No double-billing on poll timeout**: The async video helper keeps `POST` task creation strictly outside the `GET` status polling loop and stops immediately on `401`/`403`.
- **No prompt logging**: See <https://modeltunnel.ai/privacy> and <https://modeltunnel.ai/terms>.

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE) © 2026 ModelTunnel
