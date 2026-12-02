"""Explicit placeholder MCP contracts and URL overrides for all six supported hosts."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOSTS = ("codex", "cursor", "claude", "minimax", "workbuddy", "antigravity")
RECALLIUM_URL = "https://recallium.example.com/mcp"
MEM0_URL = "https://mem0.example.com/mcp"


class McpPlaceholderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def url_key(self, host: str) -> str:
        return "serverUrl" if host == "antigravity" else "url"

    def merge(self, host: str, *args: str, input_text: str = "") -> tuple[subprocess.CompletedProcess[str], Path]:
        target = self.root / (host + (".toml" if host == "codex" else ".json"))
        fragments = ROOT / "trellis" / host / "mcp"
        if host != "codex":
            fragments /= "servers.json"
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/lib/merge_host_mcp.py"),
             "--host", host, "--target", str(target), "--fragments", str(fragments), *args],
            input=input_text, text=True, capture_output=True, timeout=10,
        )
        return result, target

    def read_urls(self, host: str, path: Path) -> dict[str, str]:
        if host != "codex":
            key = self.url_key(host)
            servers = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
            return {name: entry[key] for name, entry in servers.items() if key in entry}
        return dict(re.findall(r'\[mcp_servers\.(\w+)\]\s*\nurl = "([^"]+)"', path.read_text(encoding="utf-8")))

    def test_templates_use_explicit_placeholders_without_personal_domain(self) -> None:
        for host in HOSTS:
            with self.subTest(host=host):
                if host == "codex":
                    recallium = (ROOT / "trellis/codex/mcp/recallium.toml").read_text(encoding="utf-8")
                    mem0 = (ROOT / "trellis/codex/mcp/mem0.toml").read_text(encoding="utf-8")
                    self.assertIn('url = "__RECALLIUM_URL__"', recallium)
                    self.assertIn('url = "__MEM0_URL__"', mem0)
                    self.assertNotIn("59005046.xyz", recallium + mem0)
                else:
                    raw = (ROOT / "trellis" / host / "mcp/servers.json").read_text(encoding="utf-8")
                    self.assertNotIn("59005046.xyz", raw)
                    servers = json.loads(raw)
                    key = self.url_key(host)
                    self.assertEqual(servers["recallium"][key], "__RECALLIUM_URL__")
                    self.assertEqual(servers["mem0"][key], "__MEM0_URL__")

    def test_fresh_install_without_overrides_skips_remote_placeholders(self) -> None:
        for host in HOSTS:
            with self.subTest(host=host):
                result, target = self.merge(host, "--policy", "keep")
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertEqual(self.read_urls(host, target), {})
                self.assertIn("SKIP:", result.stdout)
                self.assertIn("--recallium-url", result.stdout)
                self.assertIn("--mem0-url", result.stdout)

    def test_explicit_overrides_install_recallium_and_mem0_independently(self) -> None:
        for host in HOSTS:
            with self.subTest(host=host):
                result, target = self.merge(
                    host, "--policy", "keep",
                    "--recallium-url", RECALLIUM_URL,
                    "--mem0-url", MEM0_URL,
                )
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertEqual(
                    self.read_urls(host, target),
                    {"recallium": RECALLIUM_URL, "mem0": MEM0_URL},
                )

    def test_mem0_override_only_does_not_add_recallium(self) -> None:
        for host in HOSTS:
            with self.subTest(host=host):
                result, target = self.merge(host, "--policy", "keep", "--mem0-url", MEM0_URL)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertEqual(self.read_urls(host, target), {"mem0": MEM0_URL})

    def seed_custom(self, host: str) -> dict[str, str]:
        urls = {"mem0": "https://old.example/mem0", "recallium": "https://old.example/recallium"}
        target = self.root / (host + (".toml" if host == "codex" else ".json"))
        key = self.url_key(host)
        if host == "codex":
            target.write_text("\n".join(f'[mcp_servers.{name}]\nurl = "{url}"\n' for name, url in urls.items()), encoding="utf-8")
        else:
            target.write_text(json.dumps({"mcpServers": {name: {key: url} for name, url in urls.items()}}), encoding="utf-8")
        return urls

    def test_interactive_enter_keeps_existing_urls(self) -> None:
        for host in HOSTS:
            with self.subTest(host=host):
                urls = self.seed_custom(host)
                result, target = self.merge(host, "--policy", "overwrite", "--interactive", input_text="\n\n")
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertEqual(self.read_urls(host, target), urls)

    def test_interactive_replace_prompts_for_new_urls_when_placeholders_have_no_override(self) -> None:
        for host in HOSTS:
            with self.subTest(host=host):
                self.seed_custom(host)
                result, target = self.merge(
                    host, "--policy", "keep", "--interactive",
                    input_text=f"y\n{RECALLIUM_URL}\ny\n{MEM0_URL}\n",
                )
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertEqual(
                    self.read_urls(host, target),
                    {"recallium": RECALLIUM_URL, "mem0": MEM0_URL},
                )

    def test_on_demand_backup_skips_backup_when_unchanged_and_backs_up_on_change(self) -> None:
        for host in ("codex", "claude", "antigravity"):
            with self.subTest(host=host):
                backup_dir = self.root / f"bak-{host}"
                target = self.root / (host + (".toml" if host == "codex" else ".json"))
                key = self.url_key(host)
                if host == "codex":
                    target.write_text(
                        '[mcp_servers.gitnexus]\ncommand = "gitnexus"\nargs = ["mcp"]\n'
                        '[mcp_servers.recallium]\nurl = "https://old.example/r"\n'
                        '[mcp_servers.mem0]\nurl = "https://old.example/m"\n',
                        encoding="utf-8",
                    )
                else:
                    target.write_text(json.dumps({
                        "mcpServers": {
                            "gitnexus": {"command": "gitnexus", "args": ["mcp"]},
                            "recallium": {key: "https://old.example/r"},
                            "mem0": {key: "https://old.example/m"},
                        }
                    }), encoding="utf-8")
                res_keep, _ = self.merge(
                    host, "--policy", "keep",
                    "--backup-dir", str(backup_dir), "--backup-name", target.name,
                )
                self.assertEqual(res_keep.returncode, 0, res_keep.stderr + res_keep.stdout)
                self.assertIn("UNCHANGED:", res_keep.stdout)
                self.assertFalse(backup_dir.exists(), "unchanged merge must not create backup dir or .bak")

                res_change, _ = self.merge(
                    host, "--policy", "overwrite",
                    "--recallium-url", RECALLIUM_URL,
                    "--backup-dir", str(backup_dir), "--backup-name", target.name,
                )
                self.assertEqual(res_change.returncode, 0, res_change.stderr + res_change.stdout)
                self.assertIn("BACKUP:", res_change.stdout)
                self.assertIn("UPDATED:", res_change.stdout)
                baks = list(backup_dir.glob(f"{target.name}.*.bak"))
                self.assertEqual(len(baks), 1)
                self.assertIn("https://old.example/r", baks[0].read_text(encoding="utf-8"))
