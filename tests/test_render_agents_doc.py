"""Tests for managed-block global agent document rendering and installation."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.lib.render_agents_doc import (
    END_MARKER,
    START_MARKER,
    build_managed_block,
    render_document,
)


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "agents" / "AGENTS.global.md").read_text(encoding="utf-8")


class RenderAgentsDocUnitTests(unittest.TestCase):
    def test_fresh_install_wraps_template_in_managed_block(self) -> None:
        rendered, preserved = render_document(TEMPLATE, None)
        self.assertFalse(preserved)
        self.assertEqual(rendered, build_managed_block(TEMPLATE))
        self.assertTrue(rendered.startswith(START_MARKER + "\n"))
        self.assertTrue(rendered.endswith("\n" + END_MARKER + "\n"))
        self.assertIn(TEMPLATE.strip(), rendered)

    def test_updates_only_managed_block_preserving_surrounding_custom_rules(self) -> None:
        existing = (
            "# Personal Header\nKeep top.\n\n"
            f"{START_MARKER}\nold packaged guidance\n{END_MARKER}\n\n"
            "## Local Custom Rules\nNever touch production DB.\n"
        )
        rendered, preserved = render_document(TEMPLATE, existing)
        self.assertFalse(preserved)
        self.assertTrue(rendered.startswith("# Personal Header\nKeep top.\n\n"))
        self.assertIn(build_managed_block(TEMPLATE), rendered)
        self.assertTrue(rendered.endswith("\n## Local Custom Rules\nNever touch production DB.\n"))
        self.assertNotIn("old packaged guidance", rendered)

    def test_legacy_unmarked_custom_file_preserves_custom_content(self) -> None:
        existing = "## My Worktree Rule\nAlways ask before creating worktrees.\n"
        rendered, preserved = render_document(TEMPLATE, existing)
        self.assertTrue(preserved)
        self.assertTrue(rendered.startswith(build_managed_block(TEMPLATE)))
        self.assertIn(existing, rendered)

    def test_legacy_identical_template_upgrades_without_duplication(self) -> None:
        rendered, preserved = render_document(TEMPLATE, TEMPLATE)
        self.assertFalse(preserved)
        self.assertEqual(rendered, build_managed_block(TEMPLATE))

    def test_malformed_markers_fail_closed(self) -> None:
        for bad in (
            f"{START_MARKER}\nmissing end\n",
            f"missing start\n{END_MARKER}\n",
            f"{END_MARKER}\nreversed\n{START_MARKER}\n",
            f"{START_MARKER}\na\n{END_MARKER}\n{START_MARKER}\nb\n{END_MARKER}\n",
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "malformed AI-WORKFLOW managed block markers"):
                    render_document(TEMPLATE, bad)

    def test_antigravity_rule_stays_standalone_with_frontmatter(self) -> None:
        rendered, preserved = render_document(TEMPLATE, "old rule", antigravity_rule=True)
        self.assertFalse(preserved)
        self.assertIn("trigger: always_on\n", rendered)
        self.assertNotIn(START_MARKER, rendered)
        self.assertTrue(rendered.endswith(TEMPLATE))


@unittest.skipIf(os.name == "nt", "Bash installer tests run on POSIX")
class InstallAgentsManagedBlockTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "agents-home"
        self.backup = self.root / "backups"

    def run_agents(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "bash",
                str(ROOT / "scripts" / "install-agents.sh"),
                *args,
                "--agents-home",
                str(self.home),
                "--backup-dir",
                str(self.backup),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_refresh_preserves_custom_rules_and_skips_redundant_backup_when_unchanged(self) -> None:
        self.home.mkdir()
        target = self.home / "AGENTS.md"
        target.write_text("## Personal Rule\nKeep me alive.\n", encoding="utf-8")

        first = self.run_agents("--apply")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertIn("preserved existing custom instructions", first.stdout)
        content = target.read_text(encoding="utf-8")
        self.assertIn(START_MARKER, content)
        self.assertIn(END_MARKER, content)
        self.assertIn("## Personal Rule\nKeep me alive.\n", content)
        self.assertEqual(len(list(self.backup.glob("AGENTS.md.*.bak"))), 1)

        second = self.run_agents("--apply")
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertIn("UNCHANGED:", second.stdout)
        self.assertEqual(len(list(self.backup.glob("AGENTS.md.*.bak"))), 1)

    def test_malformed_markers_fail_before_backup_or_mutation(self) -> None:
        self.home.mkdir()
        target = self.home / "AGENTS.md"
        bad = f"{START_MARKER}\nno closing tag\n"
        target.write_text(bad, encoding="utf-8")

        result = self.run_agents("--apply")
        self.assertEqual(result.returncode, 1)
        self.assertIn("malformed AI-WORKFLOW managed block markers", result.stderr)
        self.assertEqual(target.read_text(encoding="utf-8"), bad)
        self.assertFalse(self.backup.exists())
