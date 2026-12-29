import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE_PATH = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN_ROOT = ROOT / "plugins" / "modeltunnel"
PLUGIN_MANIFEST_PATH = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
MCP_CONFIG_PATH = PLUGIN_ROOT / ".mcp.json"
MEDIA_SCRIPT_PATH = PLUGIN_ROOT / "skills" / "media" / "scripts" / "generate_media.py"
SKILL_PATHS = [
    PLUGIN_ROOT / "skills" / "media" / "SKILL.md",
    PLUGIN_ROOT / "skills" / "models" / "SKILL.md",
]


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise AssertionError(f"Missing YAML frontmatter in {path}")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            fields[key.strip()] = val.strip()
    return fields


class TestModelTunnelClaudePlugin(unittest.TestCase):
    def test_manifests_valid_and_aligned(self):
        marketplace = json.loads(MARKETPLACE_PATH.read_text(encoding="utf-8"))
        plugin = json.loads(PLUGIN_MANIFEST_PATH.read_text(encoding="utf-8"))

        self.assertEqual(marketplace["name"], "modeltunnel")
        self.assertEqual(plugin["name"], "modeltunnel")
        self.assertIn("owner", marketplace)
        self.assertTrue(marketplace["owner"]["name"])
        self.assertGreaterEqual(len(marketplace["plugins"]), 1)

        entry = marketplace["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])

        for reserved in ("claude", "anthropic"):
            self.assertNotIn(reserved, plugin["name"].lower())
            self.assertNotIn(reserved, marketplace["name"].lower())

        source = entry["source"]
        self.assertTrue(source.startswith("./"))
        self.assertNotIn("..", source)
        resolved = (ROOT / source).resolve()
        self.assertTrue(resolved.is_relative_to(ROOT))
        self.assertTrue(resolved.is_dir())
        self.assertEqual(resolved, PLUGIN_ROOT.resolve())

    def test_mcp_config_uses_oauth_endpoint_without_credentials(self):
        mcp = json.loads(MCP_CONFIG_PATH.read_text(encoding="utf-8"))
        server = mcp["mcpServers"]["modeltunnel"]
        self.assertEqual(server["type"], "http")
        self.assertEqual(server["url"], "https://modeltunnel.ai/mcp")
        self.assertNotIn("headers", server)
        self.assertNotIn("env", server)

    def test_skills_frontmatter(self):
        names = set()
        for skill_path in SKILL_PATHS:
            self.assertTrue(skill_path.is_file(), f"Missing {skill_path}")
            fm = parse_frontmatter(skill_path)
            self.assertTrue(fm.get("name"), f"Missing name in {skill_path}")
            self.assertTrue(fm.get("description"), f"Missing description in {skill_path}")
            names.add(fm["name"])
        self.assertEqual(names, {"media", "models"})

    def test_cli_dry_run_image_and_video(self):
        env = {k: v for k, v in os.environ.items() if k != "MODELTUNNEL_API_KEY"}

        img_res = subprocess.run(
            [sys.executable, str(MEDIA_SCRIPT_PATH), "image", "--prompt", "test ceramic mug", "--dry-run"],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        img_out = json.loads(img_res.stdout)
        self.assertTrue(img_out["dry_run"])
        self.assertEqual(img_out["endpoint"], "https://modeltunnel.ai/v1/images/generations")
        self.assertEqual(img_out["payload"]["model"], "dola-seedream-5-0-flash-260915")

        vid_res = subprocess.run(
            [sys.executable, str(MEDIA_SCRIPT_PATH), "video", "--prompt", "slow pan coffee cup", "--dry-run"],
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        vid_out = json.loads(vid_res.stdout)
        self.assertTrue(vid_out["dry_run"])
        self.assertEqual(vid_out["endpoint"], "https://modeltunnel.ai/v1/contents/generations/tasks")
        self.assertEqual(vid_out["payload"]["model"], "dreamina-seedance-2-0-mini-260615")

    def test_cli_budget_ceiling_blocks_request(self):
        env = {k: v for k, v in os.environ.items() if k != "MODELTUNNEL_API_KEY"}
        for subcmd in ("image", "video"):
            res = subprocess.run(
                [
                    sys.executable,
                    str(MEDIA_SCRIPT_PATH),
                    subcmd,
                    "--prompt",
                    "budget check",
                    "--max-cost-usd",
                    "0.001",
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(res.returncode, 2, f"Expected exit code 2 for {subcmd}, got {res.returncode}")
            err = json.loads(res.stderr)
            self.assertEqual(err["error"], "estimated_cost_exceeds_limit")

    def test_no_hardcoded_secret_prefixes(self):
        forbidden = ["sk-" + "mt-", "sk-" + "live-", "gh" + "p_"]
        for path in ROOT.rglob("*"):
            if ".git" in path.parts or "__pycache__" in path.parts or not path.is_file():
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            for prefix in forbidden:
                self.assertNotIn(prefix, content, f"Found forbidden prefix in {path}")


if __name__ == "__main__":
    unittest.main()
