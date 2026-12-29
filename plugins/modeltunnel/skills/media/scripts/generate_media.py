#!/usr/bin/env python3
"""Zero-dependency helper for ModelTunnel image and async video generation.

Reads MODELTUNNEL_API_KEY strictly from the environment and enforces a local
--max-cost-usd ceiling before submitting paid requests.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_BASE_URL = "https://modeltunnel.ai/v1"
DEFAULT_IMAGE_MODEL = "dola-seedream-5-0-flash-260915"
DEFAULT_VIDEO_MODEL = "dreamina-seedance-2-0-mini-260615"

# Conservative planning estimates (USD) for pre-flight cost checks.
IMAGE_UNIT_COST_USD = {
    "dola-seedream-5-0-flash-260915": 0.00954,
    "seedream-4-5-251128": 0.026,
    "dola-seedream-5-5-261028": 0.02625,
}
VIDEO_5S_720P_COST_USD = {
    "dreamina-seedance-2-0-mini-260615": 0.191,
    "dreamina-seedance-2-0-fast-260128": 0.366,
}


def estimate_image_cost(model: str) -> float:
    return IMAGE_UNIT_COST_USD.get(model, 0.05)


def estimate_video_cost(model: str, duration: int, resolution: str) -> float:
    base_5s = VIDEO_5S_720P_COST_USD.get(model, 0.50)
    res_factor = 1.0
    if resolution in ("1080p", "1080P"):
        res_factor = 2.0
    elif resolution in ("4k", "4K"):
        res_factor = 4.0
    elif resolution in ("480p", "480P"):
        res_factor = 0.6
    return round(base_5s * (max(duration, 1) / 5.0) * res_factor, 4)


def check_budget(estimated: float, max_cost: float) -> None:
    if estimated > max_cost:
        print(
            json.dumps(
                {
                    "error": "estimated_cost_exceeds_limit",
                    "estimated_cost_usd": estimated,
                    "max_cost_usd": max_cost,
                }
            ),
            file=sys.stderr,
        )
        sys.exit(2)


def get_api_key() -> str:
    key = os.environ.get("MODELTUNNEL_API_KEY", "").strip()
    if not key:
        print(
            json.dumps(
                {
                    "error": "missing_api_key",
                    "message": "Set MODELTUNNEL_API_KEY in your environment, or use the OAuth 2.1 MCP tools directly.",
                }
            ),
            file=sys.stderr,
        )
        sys.exit(1)
    return key


def get_base_url() -> str:
    return os.environ.get("MODELTUNNEL_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def http_json(url: str, method: str, api_key: str, payload: dict | None = None, timeout: int = 120) -> tuple[int, dict]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {"raw_error": body[:500]}
        return exc.code, parsed


def download_file(url: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=180) as resp:
        out_path.write_bytes(resp.read())


def run_image(args: argparse.Namespace) -> None:
    estimated = estimate_image_cost(args.model)
    check_budget(estimated, args.max_cost_usd)

    endpoint = f"{get_base_url()}/images/generations"
    payload = {
        "model": args.model,
        "prompt": args.prompt,
        "size": args.size,
        "n": 1,
        "watermark": False,
    }

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "endpoint": endpoint,
                    "estimated_cost_usd": estimated,
                    "max_cost_usd": args.max_cost_usd,
                    "payload": payload,
                },
                indent=2,
            )
        )
        return

    api_key = get_api_key()
    started = time.time()
    status, data = http_json(endpoint, "POST", api_key, payload)
    if status >= 400:
        print(json.dumps({"error": "image_request_failed", "status": status, "details": data}), file=sys.stderr)
        sys.exit(1)

    items = data.get("data") or []
    if not items:
        print(json.dumps({"error": "empty_image_response", "details": data}), file=sys.stderr)
        sys.exit(1)

    item = items[0]
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    saved_to = None
    if item.get("b64_json"):
        out_path.write_bytes(base64.b64decode(item["b64_json"]))
        saved_to = str(out_path)
    elif item.get("url"):
        download_file(item["url"], out_path)
        saved_to = str(out_path)

    print(
        json.dumps(
            {
                "model": args.model,
                "estimated_cost_usd": estimated,
                "elapsed_seconds": round(time.time() - started, 2),
                "output_path": saved_to,
                "url": item.get("url"),
                "usage": data.get("usage"),
            },
            indent=2,
        )
    )


def run_video(args: argparse.Namespace) -> None:
    estimated = estimate_video_cost(args.model, args.duration, args.resolution)
    check_budget(estimated, args.max_cost_usd)

    base = get_base_url()
    create_url = f"{base}/contents/generations/tasks"
    content: list[dict] = [{"type": "text", "text": args.prompt}]
    if args.image_url:
        content.append({"type": "image_url", "image_url": {"url": args.image_url}})

    payload = {
        "model": args.model,
        "content": content,
        "resolution": args.resolution,
        "ratio": args.ratio,
        "duration": args.duration,
        "generate_audio": False,
        "watermark": False,
    }

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "endpoint": create_url,
                    "estimated_cost_usd": estimated,
                    "max_cost_usd": args.max_cost_usd,
                    "payload": payload,
                },
                indent=2,
            )
        )
        return

    api_key = get_api_key()
    started = time.time()
    status, created = http_json(create_url, "POST", api_key, payload)
    if status >= 400:
        print(json.dumps({"error": "video_create_failed", "status": status, "details": created}), file=sys.stderr)
        sys.exit(1)

    task_id = created.get("id") or created.get("task_id")
    if not task_id:
        print(json.dumps({"error": "missing_task_id", "details": created}), file=sys.stderr)
        sys.exit(1)

    poll_url = f"{create_url}/{task_id}"
    last_data: dict = created
    for attempt in range(1, args.max_polls + 1):
        time.sleep(args.poll_interval)
        p_status, p_data = http_json(poll_url, "GET", api_key, timeout=60)
        # Never re-create the task on transient errors; stop immediately on 401/403.
        if p_status in (401, 403):
            print(
                json.dumps({"error": "auth_or_quota_error", "task_id": task_id, "status": p_status, "details": p_data}),
                file=sys.stderr,
            )
            sys.exit(1)
        if p_status == 429 or p_status >= 500:
            time.sleep(min(args.poll_interval * attempt, 30))
            continue
        if p_status >= 400:
            print(
                json.dumps({"error": "video_poll_failed", "task_id": task_id, "status": p_status, "details": p_data}),
                file=sys.stderr,
            )
            sys.exit(1)

        last_data = p_data
        state = str(p_data.get("status", "")).lower()
        if state in ("succeeded", "completed"):
            video_url = (
                (p_data.get("content") or {}).get("video_url")
                or p_data.get("video_url")
                or (p_data.get("output") or {}).get("video_url")
            )
            out_path = Path(args.out)
            saved_to = None
            if video_url:
                download_file(video_url, out_path)
                saved_to = str(out_path)
            print(
                json.dumps(
                    {
                        "task_id": task_id,
                        "model": args.model,
                        "status": state,
                        "estimated_cost_usd": estimated,
                        "elapsed_seconds": round(time.time() - started, 2),
                        "output_path": saved_to,
                        "video_url": video_url,
                        "usage": p_data.get("usage"),
                    },
                    indent=2,
                )
            )
            return
        if state in ("failed", "cancelled", "canceled"):
            print(
                json.dumps({"error": "video_task_failed", "task_id": task_id, "status": state, "details": p_data}),
                file=sys.stderr,
            )
            sys.exit(1)

    print(
        json.dumps(
            {
                "error": "poll_timeout",
                "message": "Task may still be running. Poll this task_id rather than creating a new task.",
                "task_id": task_id,
                "last_status": last_data.get("status"),
            }
        ),
        file=sys.stderr,
    )
    sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ModelTunnel image & async video CLI helper")
    sub = parser.add_subparsers(dest="command", required=True)

    img = sub.add_parser("image", help="Generate a single watermark-free image")
    img.add_argument("--prompt", required=True, help="Image generation prompt")
    img.add_argument("--model", default=DEFAULT_IMAGE_MODEL, help=f"Model ID (default: {DEFAULT_IMAGE_MODEL})")
    img.add_argument("--size", default="1024x1024", help="Output size (default: 1024x1024)")
    img.add_argument("--out", default="./out/image.png", help="Output file path")
    img.add_argument("--max-cost-usd", type=float, default=0.50, help="Pre-flight cost ceiling in USD (default: 0.50)")
    img.add_argument("--dry-run", action="store_true", help="Print payload & cost estimate without making API calls")
    img.set_defaults(func=run_image)

    vid = sub.add_parser("video", help="Create and poll an async video generation task")
    vid.add_argument("--prompt", required=True, help="Video motion/scene prompt")
    vid.add_argument("--model", default=DEFAULT_VIDEO_MODEL, help=f"Model ID (default: {DEFAULT_VIDEO_MODEL})")
    vid.add_argument("--ratio", default="16:9", help="Aspect ratio (default: 16:9)")
    vid.add_argument("--resolution", default="720p", help="Resolution (default: 720p)")
    vid.add_argument("--duration", type=int, default=5, help="Duration in seconds (default: 5)")
    vid.add_argument("--image-url", default="", help="Optional first-frame reference image URL")
    vid.add_argument("--poll-interval", type=int, default=5, help="Seconds between GET status polls (default: 5)")
    vid.add_argument("--max-polls", type=int, default=40, help="Maximum GET status polls (default: 40)")
    vid.add_argument("--out", default="./out/video.mp4", help="Output file path")
    vid.add_argument("--max-cost-usd", type=float, default=1.00, help="Pre-flight cost ceiling in USD (default: 1.00)")
    vid.add_argument("--dry-run", action="store_true", help="Print payload & cost estimate without making API calls")
    vid.set_defaults(func=run_video)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
