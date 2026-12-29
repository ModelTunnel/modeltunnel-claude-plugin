---
name: media
description: Generate or edit images (Seedream 5.0 Flash, Seedream 4.5, Seedream 5.5) and create short AI videos (Seedance 2.0 Mini, Seedance 2.0 Fast, Veo 3.1) using ModelTunnel. Use when the user asks for product shots, storyboards, thumbnails, image restyling, B-roll, or image-to-video generation.
---

# ModelTunnel Media Generation & Editing

Prefer the bundled **`modeltunnel` OAuth 2.1 MCP tools** whenever connected:

- `generate_image` — watermark-free image generation (defaults to `dola-seedream-5-0-flash-260915` at ~$0.00954/image)
- `edit_image` — edit, relight, or restyle an existing image URL (Seedream 5.5 / 5.0 / GPT Image)
- `generate_video` — start an async video task (`dreamina-seedance-2-0-mini-260615`, `dreamina-seedance-2-0-fast-260128`, or Veo 3.1)
- `get_video_status` — poll an existing async video task until completion
- `get_balance` — check remaining account balance before batch runs

## Headless / Script Fallback

When running inside CI, shell automation, or without an interactive MCP connection, use the bundled zero-dependency Python script:

```bash
# Preview payload & estimated cost without spending anything (no API key needed)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media/scripts/generate_media.py" image \
  --prompt "Matte black espresso machine on travertine stone, soft studio light" \
  --out ./out/espresso.png \
  --dry-run

# Generate image (reads MODELTUNNEL_API_KEY from environment)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media/scripts/generate_media.py" image \
  --prompt "Matte black espresso machine on travertine stone, soft studio light" \
  --out ./out/espresso.png \
  --max-cost-usd 0.10

# Generate 5s 720p video with async polling (reads MODELTUNNEL_API_KEY from environment)
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media/scripts/generate_media.py" video \
  --prompt "Slow dolly-in on a ceramic coffee cup on oak table, morning light" \
  --ratio 16:9 \
  --resolution 720p \
  --duration 5 \
  --out ./out/coffee.mp4 \
  --max-cost-usd 0.50
```

## Cost & Safety Guardrails

1. **Cheapest adequate default**: Use `dola-seedream-5-0-flash-260915` ($0.00954/img) for draft images and `dreamina-seedance-2-0-mini-260615` (~$0.19/5s 720p clip) for draft videos unless the user explicitly asks for a higher-tier model (e.g., Seedream 4.5/5.5 or Seedance 2.0 Fast).
2. **Confirm before batches**: Estimate total cost first (`get_balance` + unit cost × count) and ask the user for confirmation before generating **more than 4 assets** or spending **over $1.00**.
3. **Never re-create on poll timeout**: Video generation is asynchronous. If `get_video_status` or the polling loop times out or encounters a transient `429`/`5xx`, poll the existing `task_id` rather than submitting a second `POST` request (which would bill twice).
4. **Stop on quota/auth errors**: On `401` or `403`, stop immediately and notify the user instead of retrying.
5. **No embedded credentials**: Never hardcode or print `MODELTUNNEL_API_KEY`; always read it from the environment or use OAuth 2.1 MCP auth.
6. **Report real outputs**: Return the generated file path(s) or URL(s), model ID, task ID (for video), and actual token/cost usage reported by the API.
