import errno
import json
import os
try:
    import pty
except ImportError:
    pty = None  # type: ignore[assignment]
import re
import select
import signal
import subprocess
import sys
import tempfile
try:
    import termios
except ImportError:
    termios = None  # type: ignore[assignment]
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_TDD = "---\nname: tdd\ndescription: Upstream TDD.\n---\nupstream tdd\n"


@unittest.skipIf(os.name == "nt" or pty is None, "POSIX PTY / Bash installer tests run on Unix CI")
class InteractiveInstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.project = self.root / "project"
        self.project.mkdir()
        (self.project / "AGENTS.md").write_text("project-owned\n", encoding="utf-8")

    def env(self) -> dict[str, str]:
        return {
            **os.environ,
            "HOME": str(self.home),
            "CODEX_HOME": str(self.home / ".codex"),
        }

    def run_install(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(ROOT / "scripts" / "install.sh"), *args],
            cwd=str(cwd or ROOT),
            text=True,
            capture_output=True,
            check=False,
            env=self.env(),
        )

    def run_mcp_merge(
        self,
        *args: str,
        input_text: str = "",
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "lib" / "merge_host_mcp.py"), *args],
            cwd=ROOT,
            text=True,
            input=input_text,
            capture_output=True,
            check=False,
        )

    def test_codex_interactive_mcp_urls_can_be_kept_or_replaced_independently(self) -> None:
        target = self.root / "config.toml"
        target.write_text(
            '[mcp_servers.recallium]\ntype = "http"\nurl = "https://old.example/recallium"\n\n'
            '[mcp_servers.mem0]\ntype = "http"\nurl = "https://old.example/mem0"\n',
            encoding="utf-8",
        )

        result = self.run_mcp_merge(
            "--host",
            "codex",
            "--target",
            str(target),
            "--fragments",
            str(ROOT / "trellis" / "codex" / "mcp"),
            "--policy",
            "overwrite",
            "--interactive",
            "--mem0-url",
            "https://new.example/mem0",
            input_text="n\ny\n",
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        text = target.read_text(encoding="utf-8")
        self.assertIn('url = "https://old.example/recallium"', text)
        self.assertIn('url = "https://new.example/mem0"', text)
        self.assertNotIn("https://old.example/mem0", text)
        self.assertIn("Existing Codex recallium URL: https://old.example/recallium", result.stderr)
        self.assertIn("Existing Codex mem0 URL: https://old.example/mem0", result.stderr)

    def test_cursor_interactive_mcp_urls_can_be_replaced_or_kept_independently(self) -> None:
        target = self.root / "mcp.json"
        target.write_text(
            json.dumps(
                {
                    "mcpServers": {
                        "recallium": {"url": "https://old.example/recallium", "transport": "http"},
                        "mem0": {"url": "https://old.example/mem0", "transport": "http"},
                    }
                }
            ),
            encoding="utf-8",
        )

        result = self.run_mcp_merge(
            "--host",
            "cursor",
            "--target",
            str(target),
            "--fragments",
            str(ROOT / "trellis" / "cursor" / "mcp" / "servers.json"),
            "--policy",
            "keep",
            "--recallium-url",
            "https://recallium.example.test/mcp",
            "--interactive",
            input_text="y\nn\n",
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        data = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(data["mcpServers"]["recallium"]["url"], "https://recallium.example.test/mcp")
        self.assertEqual(data["mcpServers"]["mem0"]["url"], "https://old.example/mem0")
        self.assertIn("Existing Cursor recallium URL: https://old.example/recallium", result.stderr)
        self.assertIn("Existing Cursor mem0 URL: https://old.example/mem0", result.stderr)

    def test_interactive_merge_prompts_for_missing_placeholder_servers(self) -> None:
        target = self.root / "config.toml"
        target.write_text("", encoding="utf-8")

        result = self.run_mcp_merge(
            "--host",
            "codex",
            "--target",
            str(target),
            "--fragments",
            str(ROOT / "trellis" / "codex" / "mcp"),
            "--policy",
            "keep",
            "--interactive",
            input_text="n\ny\nhttps://mem0.example.test/mcp\n",
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        text = target.read_text(encoding="utf-8")
        self.assertIn('[mcp_servers.mem0]\nurl = "https://mem0.example.test/mcp"', text)
        self.assertNotIn("[mcp_servers.recallium]", text)
        self.assertIn("Add Codex recallium URL now?", result.stderr)
        self.assertIn("Add Codex mem0 URL now?", result.stderr)

    def test_codex_merge_rejects_remote_http_before_mutating_target(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        config = codex_home / "config.toml"
        original = "[features]\nmemories = true\n"
        config.write_text(original, encoding="utf-8")

        result = self.run_install(
            "codex-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "http://memory.example.test/mcp",
            "--skip-project",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("insecure remote HTTP", result.stderr)
        self.assertEqual(config.read_text(encoding="utf-8"), original)

    def test_cursor_merge_rejects_remote_http_before_mutating_target(self) -> None:
        mcp_file = self.home / ".cursor" / "mcp.json"
        mcp_file.parent.mkdir(parents=True)
        original = '{"mcpServers":{"existing":{"command":"keep"}}}\n'
        mcp_file.write_text(original, encoding="utf-8")

        result = self.run_install(
            "cursor-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "http://memory.example.test/mcp",
            "--mcp-file",
            str(mcp_file),
            "--skip-project",
            "--backup-dir",
            str(self.root / "backup"),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("insecure remote HTTP", result.stderr)
        self.assertEqual(mcp_file.read_text(encoding="utf-8"), original)

    def test_mcp_merge_allows_loopback_http_for_local_development(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text("", encoding="utf-8")

        for url in (
            "http://localhost:8102/mcp",
            "http://127.0.0.1:8102/mcp",
            "http://[::1]:8102/mcp",
        ):
            with self.subTest(url=url):
                result = self.run_install(
                    "codex-merge",
                    "--mcp-overwrite",
                    "--mem0-url",
                    url,
                    "--skip-project",
                    "--codex-home",
                    str(codex_home),
                    "--backup-dir",
                    str(self.root / "backup"),
                    "--replace",
                )
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_mcp_merge_allows_private_network_http_for_self_hosted_services(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text("", encoding="utf-8")

        for url in (
            "http://10.0.0.8:3000/mcp",
            "http://172.16.4.9:3000/mcp",
            "http://192.168.50.160:3000/",
            "http://[fd00::10]:3000/mcp",
        ):
            with self.subTest(url=url):
                result = self.run_install(
                    "codex-merge",
                    "--mcp-overwrite",
                    "--mem0-url",
                    url,
                    "--skip-project",
                    "--codex-home",
                    str(codex_home),
                    "--backup-dir",
                    str(self.root / "backup"),
                    "--replace",
                )
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_mcp_merge_rejects_non_private_special_use_http_addresses(self) -> None:
        for url in (
            "http://169.254.10.20:3000/mcp",
            "http://192.0.2.10:3000/mcp",
        ):
            with self.subTest(url=url):
                result = self.run_install(
                    "codex-merge",
                    "--mcp-overwrite",
                    "--mem0-url",
                    url,
                    "--skip-project",
                    "--codex-home",
                    str(self.home / ".codex"),
                    "--backup-dir",
                    str(self.root / "backup"),
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("insecure remote HTTP", result.stderr)

    def test_codex_merge_validates_single_quoted_toml_url(self) -> None:
        fragments = self.root / "fragments"
        fragments.mkdir()
        (fragments / "recallium.toml").write_text(
            "[mcp_servers.recallium]\nurl = 'http://memory.example.test/mcp'\n",
            encoding="utf-8",
        )
        target = self.root / "config.toml"
        original = "[features]\nmemories = true\n"
        target.write_text(original, encoding="utf-8")

        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "lib" / "merge_host_mcp.py"),
                "--host",
                "codex",
                "--target",
                str(target),
                "--fragments",
                str(fragments),
                "--policy",
                "overwrite",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("insecure remote HTTP", result.stderr)
        self.assertEqual(target.read_text(encoding="utf-8"), original)

    def test_no_args_non_tty_exits_2(self) -> None:
        result = subprocess.run(
            ["bash", str(ROOT / "scripts" / "install.sh")],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
            stdin=subprocess.DEVNULL,
            env=self.env(),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("interactive", result.stderr.lower() + result.stdout.lower())

    def prepare_profile_ownership(self, agent: str) -> tuple[Path, Path, bytes]:
        skills = self.home / (".agents" if agent == "codex" else ".cursor") / "skills"
        (skills / "tdd").mkdir(parents=True)
        (skills / "tdd" / "SKILL.md").write_text(UPSTREAM_TDD, encoding="utf-8")
        lock = self.home / ".agents" / ".skill-lock.json"
        lock.parent.mkdir(parents=True, exist_ok=True)
        original = (
            '{"version":3, "skills": {"tdd":{"source":"mattpocock/skills"},'
            '"unrelated":{"source":"keep"}}, "lastSelectedAgents":["cursor"],'
            '"dismissed":{"keep":true}}\n'
        ).encode()
        lock.write_bytes(original)
        mock_bin = self.root / "bin"
        mock_bin.mkdir()
        graphify = mock_bin / "graphify"
        graphify.write_text(
            '#!/usr/bin/env bash\nset -euo pipefail\n'
            '[[ "$*" == "--version" || "$*" == "--help" ]] && exit 0\n'
            '[[ "$*" == "install --platform agents" ]] || exit 2\n'
            'mkdir -p "$HOME/.agents/skills/graphify"\n'
            'cp "$AI_WORKFLOW_TEST_GRAPHIFY" "$HOME/.agents/skills/graphify/SKILL.md"\n',
            encoding="utf-8",
        )
        graphify.chmod(0o755)
        for name in ("gitnexus", "trellis"):
            tool = mock_bin / name
            tool.write_text("#!/usr/bin/env bash\nexit 0\n")
            tool.chmod(0o755)
        (self.root / "graphify.md").write_text("local Graphify fixture\n", encoding="utf-8")
        return skills, lock, original

    def run_full_profile_tty(
        self, agent: str, *, replace_skills: str = "y", ownership: str | None = None
    ) -> str:
        prompts = [(r"Select agents[^\r\n]*: ", "1" if agent == "codex" else "2"),
                   (r"Choice \[1-2\]: ", "1")]
        if agent == "cursor":
            # The temporary working directory is not a Git repository: choose skip.
            prompts.append((r"Choice \[1-2\]: ", "2"))
        prompts.extend([
            (r"Proceed\? \[Y/n\]: ", "y"),
            (r"Existing skills[^\r\n]*backup and replace\? \[y/N\]: ", replace_skills),
        ])
        if ownership is not None:
            prompts.append((r"Take ownership[^\r\n]*\[y/N\]: ", ownership))
        prompts.append((r"Overwrite existing [^\r\n]*MCP entries[^\r\n]*\[y/N\]: ", "n"))
        prompts.append((r"Add [^\r\n]*recallium URL now\? \[y/N\]: ", "n"))
        prompts.append((r"Add [^\r\n]*mem0 URL now\? \[y/N\]: ", "n"))
        env = self.env()
        env.pop("XDG_STATE_HOME", None)
        env.pop("CURSOR_MCP_FILE", None)
        env.update(
            PATH=str(self.root / "bin") + os.pathsep + env["PATH"],
            AI_WORKFLOW_TEST_GRAPHIFY=str(self.root / "graphify.md"),
        )
        master, slave = pty.openpty()
        try:
            attributes = termios.tcgetattr(slave)
            attributes[3] &= ~termios.ECHO
            termios.tcsetattr(slave, termios.TCSANOW, attributes)
            process = subprocess.Popen(
                ["bash", str(ROOT / "scripts" / "install.sh")],
                cwd=self.project, env=env, stdin=slave, stdout=slave, stderr=slave,
                start_new_session=True,
            )
        except BaseException:
            os.close(master)
            raise
        finally:
            os.close(slave)
        output = bytearray()
        prompt_index = 0
        consumed = 0
        deadline = time.monotonic() + 20
        try:
            while True:
                transcript = output.decode("utf-8", errors="replace")
                if prompt_index < len(prompts):
                    pattern, answer = prompts[prompt_index]
                    match = re.search(pattern, transcript[consumed:])
                    if match:
                        consumed += match.end()
                        os.write(master, (answer + "\n").encode())
                        prompt_index += 1
                    elif any(re.search(later, transcript[consumed:])
                             for later, _ in prompts[prompt_index + 1:]):
                        self.fail(f"TTY installer skipped required prompt {pattern!r}:\n{transcript}")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    self.fail(f"TTY installer timed out at prompt {prompt_index}:\n{transcript}")
                readable, _, _ = select.select([master], [], [], min(remaining, 0.2))
                if not readable:
                    continue
                try:
                    chunk = os.read(master, 65536)
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not chunk:
                    break
                output.extend(chunk)
            transcript = output.decode("utf-8", errors="replace")
            self.assertEqual(process.wait(timeout=2), 0, transcript)
            self.assertEqual(prompt_index, len(prompts), transcript)
            self.assertIn("Done.", transcript)
            self.assertEqual((self.project / "AGENTS.md").read_text(), "project-owned\n")
            self.assertFalse((self.project / ".cursor").exists())
            self.assertFalse((self.project / ".codex").exists())
            return transcript
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=2)
            os.close(master)

    def test_codex_full_tty_accepts_separate_skill_ownership(self) -> None:
        skills, lock, original = self.prepare_profile_ownership("codex")

        transcript = self.run_full_profile_tty("codex", ownership="y")

        expected = json.loads(original)
        del expected["skills"]["tdd"]
        self.assertEqual(json.loads(lock.read_bytes()), expected)
        self.assertEqual((skills / "tdd" / "SKILL.md").read_bytes(),
                         (ROOT / "skills" / "tdd" / "SKILL.md").read_bytes())
        ownership_prompt = next(line for line in transcript.splitlines() if "Take ownership" in line)
        self.assertIn(str(lock), ownership_prompt)
        backups = list((skills.parent / ".ai-workflow-backups").glob(".skill-lock.json.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), original)

    def test_codex_full_tty_default_declines_skill_ownership(self) -> None:
        skills, lock, original = self.prepare_profile_ownership("codex")

        self.run_full_profile_tty("codex", ownership="")

        self.assertEqual(lock.read_bytes(), original)
        self.assertEqual((skills / "tdd" / "SKILL.md").read_bytes(),
                         (ROOT / "skills" / "tdd" / "SKILL.md").read_bytes())
        self.assertEqual(list((skills.parent / ".ai-workflow-backups").glob(".skill-lock.json.*.bak")), [])

    def test_cursor_full_tty_adopts_shared_global_skill_lock(self) -> None:
        skills, lock, original = self.prepare_profile_ownership("cursor")
        adjacent_lock = self.home / ".cursor" / ".skill-lock.json"
        adjacent_lock.write_text('{"skills":{"tdd":{"source":"leave-adjacent"}}}\n')
        adjacent_original = adjacent_lock.read_bytes()

        transcript = self.run_full_profile_tty("cursor", ownership="y")

        expected = json.loads(original)
        del expected["skills"]["tdd"]
        self.assertEqual(json.loads(lock.read_bytes()), expected)
        self.assertEqual(adjacent_lock.read_bytes(), adjacent_original)
        self.assertEqual((skills / "tdd" / "SKILL.md").read_bytes(),
                         (ROOT / "skills" / "tdd" / "SKILL.md").read_bytes())
        ownership_prompt = next(line for line in transcript.splitlines() if "Take ownership" in line)
        self.assertIn(str(lock), ownership_prompt)
        backups = list((skills.parent / ".ai-workflow-backups").glob(".skill-lock.json.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), original)

    def test_codex_full_tty_skipping_skills_preserves_ownership(self) -> None:
        skills, lock, original = self.prepare_profile_ownership("codex")

        transcript = self.run_full_profile_tty("codex", replace_skills="n")

        self.assertIn("SKIP: Codex skills", transcript)
        self.assertNotIn("Take ownership", transcript)
        self.assertEqual(lock.read_bytes(), original)
        self.assertEqual((skills / "tdd" / "SKILL.md").read_text(), UPSTREAM_TDD)
        self.assertEqual(list((skills.parent / ".ai-workflow-backups").glob(".skill-lock.json.*.bak")), [])

    def test_codex_merge_installs_user_hooks_with_skip_flag(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text("[features]\nmemories = true\n", encoding="utf-8")

        result = self.run_install(
            "codex-merge",
            "--mcp-overwrite",
            "--recallium-url",
            "https://example.test/recallium",
            "--mem0-url",
            "https://example.test/mem0",
            "--skip-project",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        text = (codex_home / "config.toml").read_text(encoding="utf-8")
        self.assertIn("[mcp_servers.recallium]", text)
        self.assertIn("[mcp_servers.mem0]", text)
        self.assertTrue((codex_home / "hooks.json").is_file())
        self.assertTrue((codex_home / "hooks" / "session-start.sh").is_file())
        self.assertFalse((self.project / ".codex").exists())

    def test_codex_merge_backs_up_dangling_config_symlink(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        config = codex_home / "config.toml"
        missing_target = self.root / "missing-config.toml"
        config.symlink_to(missing_target)
        backup_dir = self.root / "backup"

        result = self.run_install(
            "codex-merge",
            "--mcp-overwrite",
            "--skip-project",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(backup_dir),
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertTrue(config.is_file())
        self.assertFalse(config.is_symlink())
        backups = list(backup_dir.glob("config.toml.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].is_symlink())
        self.assertEqual(os.readlink(backups[0]), str(missing_target))

    def test_codex_merge_installs_user_hooks_when_not_in_git_repo(self) -> None:
        orphan = self.root / "orphan"
        orphan.mkdir()
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text("", encoding="utf-8")

        result = self.run_install(
            "codex-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "https://example.test/mem0",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
            cwd=orphan,
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertTrue((codex_home / "hooks.json").is_file())
        self.assertTrue((codex_home / "hooks" / "session-start.sh").is_file())
        self.assertFalse((orphan / ".codex").exists())

    def test_codex_merge_cwd_git_repo_is_not_auto_project_root(self) -> None:
        """Cwd git toplevel alone must not install project hooks."""
        repo = self.root / "git-repo"
        repo.mkdir()
        subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
        (repo / "AGENTS.md").write_text("owned\n", encoding="utf-8")
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text("", encoding="utf-8")

        result = self.run_install(
            "codex-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "https://example.test/mem0",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
            cwd=repo,
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertTrue((codex_home / "hooks.json").is_file())
        self.assertTrue((codex_home / "hooks" / "session-start.sh").is_file())
        self.assertFalse((repo / ".codex").exists())
        self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "owned\n")

    def test_codex_merge_ignores_project_root_and_writes_user_hooks(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text("", encoding="utf-8")

        result = self.run_install(
            "codex-merge",
            "--mcp-keep",
            "--mem0-url",
            "https://example.test/mem0",
            "--project-root",
            str(self.project),
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertFalse((self.project / ".codex").exists())
        hooks_json = codex_home / "hooks.json"
        self.assertTrue(hooks_json.is_file())
        self.assertTrue((codex_home / "hooks" / "session-start.sh").is_file())
        self.assertIn(str(codex_home / "hooks" / "session-start.sh"), hooks_json.read_text(encoding="utf-8"))
        self.assertIn("bash ", hooks_json.read_text(encoding="utf-8"))
        self.assertEqual((self.project / "AGENTS.md").read_text(encoding="utf-8"), "project-owned\n")

    def test_cursor_merge_mcp_and_project_rules(self) -> None:
        mcp_file = self.home / ".cursor" / "mcp.json"
        mcp_file.parent.mkdir(parents=True)
        mcp_file.write_text(
            json.dumps({"mcpServers": {"recallium": {"url": "http://old", "transport": "http"}}}),
            encoding="utf-8",
        )

        keep = self.run_install(
            "cursor-merge",
            "--mcp-keep",
            "--mem0-url",
            "https://example.test/mem0",
            "--mcp-file",
            str(mcp_file),
            "--project-root",
            str(self.project),
            "--backup-dir",
            str(self.root / "backup"),
        )
        self.assertEqual(keep.returncode, 0, keep.stderr + keep.stdout)
        data = json.loads(mcp_file.read_text(encoding="utf-8"))
        self.assertEqual(data["mcpServers"]["recallium"]["url"], "http://old")
        self.assertIn("gitnexus", data["mcpServers"])
        self.assertIn("mem0", data["mcpServers"])
        rules = self.project / ".cursor" / "rules" / "ai-workflow-global.mdc"
        self.assertTrue(rules.is_file())
        rules_text = rules.read_text(encoding="utf-8")
        agents_body = (ROOT / "agents" / "AGENTS.global.md").read_text(encoding="utf-8")
        self.assertTrue(rules_text.startswith("---\n"))
        self.assertIn("alwaysApply: true", rules_text)
        # Body after frontmatter must match agents/AGENTS.global.md (dynamic generation).
        _, _, body = rules_text.split("---", 2)
        self.assertEqual(
            body.lstrip("\n").rstrip("\n"),
            agents_body.rstrip("\n"),
        )
        self.assertTrue((self.project / ".cursor" / "hooks.json").is_file())
        self.assertEqual((self.project / "AGENTS.md").read_text(encoding="utf-8"), "project-owned\n")

    def test_cursor_merge_conflict_without_replace(self) -> None:
        mcp_file = self.home / ".cursor" / "mcp.json"
        mcp_file.parent.mkdir(parents=True)
        original_mcp = '{"mcpServers":{}}'
        mcp_file.write_text(original_mcp, encoding="utf-8")
        cursor_dir = self.project / ".cursor"
        cursor_dir.mkdir()
        (cursor_dir / "hooks.json").write_text("{}", encoding="utf-8")

        result = self.run_install(
            "cursor-merge",
            "--mcp-keep",
            "--mem0-url",
            "https://example.test/mem0",
            "--mcp-file",
            str(mcp_file),
            "--project-root",
            str(self.project),
            "--backup-dir",
            str(self.root / "backup"),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CONFLICT", result.stderr)
        self.assertEqual(mcp_file.read_text(encoding="utf-8"), original_mcp)

    def test_codex_merge_user_hook_conflict_restores_mcp(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        config = codex_home / "config.toml"
        original_config = '[mcp_servers.other]\ncommand = "keep"\n'
        config.write_text(original_config, encoding="utf-8")
        (codex_home / "hooks.json").write_text("existing\n", encoding="utf-8")

        result = self.run_install(
            "codex-merge",
            "--mcp-overwrite",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CONFLICT", result.stderr)
        self.assertEqual(config.read_text(encoding="utf-8"), original_config)
        self.assertEqual((codex_home / "hooks.json").read_text(encoding="utf-8"), "existing\n")

    def test_codex_merge_preserves_existing_hooks_and_idempotently_adds_session_start(self) -> None:
        codex_home = self.home / ".codex"
        hooks_dir = codex_home / "hooks"
        hooks_dir.mkdir(parents=True)
        (codex_home / "config.toml").write_text("", encoding="utf-8")
        existing = {
            "hooks": {
                "PermissionRequest": [
                    {
                        "matcher": "",
                        "hooks": [{"type": "command", "command": "keep-permission-hook"}],
                    }
                ]
            }
        }
        (codex_home / "hooks.json").write_text(
            json.dumps(existing, indent=2) + "\n",
            encoding="utf-8",
        )
        custom_hook = hooks_dir / "custom.sh"
        custom_hook.write_text("#!/usr/bin/env bash\n", encoding="utf-8")

        args = (
            "codex-merge",
            "--mcp-keep",
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(self.root / "backup"),
        )
        first = self.run_install(*args)
        self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
        second = self.run_install(*args)
        self.assertEqual(second.returncode, 0, second.stderr + second.stdout)

        data = json.loads((codex_home / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(data["hooks"]["PermissionRequest"], existing["hooks"]["PermissionRequest"])
        self.assertEqual(len(data["hooks"]["SessionStart"]), 1)
        command = data["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        self.assertIn(str(hooks_dir / "session-start.sh"), command)
        self.assertTrue(custom_hook.is_file())
        self.assertTrue((hooks_dir / "session-start.sh").is_file())

    def test_cursor_merge_backs_up_dangling_mcp_symlink(self) -> None:
        cursor_home = self.home / ".cursor"
        cursor_home.mkdir(parents=True)
        mcp_file = cursor_home / "mcp.json"
        missing_target = self.root / "missing-mcp.json"
        mcp_file.symlink_to(missing_target)
        backup_dir = self.root / "backup"

        result = self.run_install(
            "cursor-merge",
            "--mcp-overwrite",
            "--mcp-file",
            str(mcp_file),
            "--skip-project",
            "--backup-dir",
            str(backup_dir),
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertTrue(mcp_file.is_file())
        self.assertFalse(mcp_file.is_symlink())
        backups = list(backup_dir.glob("mcp.json.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].is_symlink())
        self.assertEqual(os.readlink(backups[0]), str(missing_target))

    def test_cursor_merge_rejects_packaged_mcp_fragment_as_target(self) -> None:
        fragment = ROOT / "trellis" / "cursor" / "mcp" / "servers.json"
        before = fragment.read_text(encoding="utf-8")

        result = self.run_install(
            "cursor-merge",
            "--dry-run",
            "--mcp-file",
            str(fragment),
            "--skip-project",
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("package MCP fragment", result.stderr)
        self.assertEqual(fragment.read_text(encoding="utf-8"), before)

    def test_existing_skills_cli_still_works(self) -> None:
        target = self.root / "skills"
        result = self.run_install("skills", "--dry-run", "--target", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DRY-RUN", result.stdout)

    def test_codex_merge_mcp_overwrite_and_user_hooks_only(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir(parents=True)
        (codex_home / "config.toml").write_text(
            '[mcp_servers.recallium]\ntype = "http"\nurl = "http://old.example/mcp"\n\n'
            '[mcp_servers.other]\ncommand = "keep-me"\n',
            encoding="utf-8",
        )
        project_codex = self.project / ".codex"
        old_hooks = project_codex / "hooks"
        old_hooks.mkdir(parents=True)
        (project_codex / "hooks.json").write_text("old hooks\n", encoding="utf-8")
        (old_hooks / "obsolete.sh").write_text("obsolete\n", encoding="utf-8")
        unrelated = project_codex / "project-owned.txt"
        unrelated.write_text("keep\n", encoding="utf-8")
        backup_dir = self.root / "backup"

        result = self.run_install(
            "codex-merge",
            "--apply",
            "--mcp-overwrite",
            "--recallium-url",
            "https://recallium.example.test/mcp",
            "--mem0-url",
            "https://example.test/mem0",
            "--project-root",
            str(self.project),
            "--codex-home",
            str(codex_home),
            "--backup-dir",
            str(backup_dir),
            "--replace",
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        text = (codex_home / "config.toml").read_text(encoding="utf-8")
        self.assertIn("https://recallium.example.test/mcp", text)
        self.assertNotIn("http://old.example/mcp", text)
        self.assertIn("[mcp_servers.other]", text)
        self.assertTrue((codex_home / "hooks.json").is_file())
        self.assertTrue((codex_home / "hooks" / "session-start.sh").is_file())
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep\n")
        self.assertTrue((old_hooks / "obsolete.sh").is_file())
        self.assertEqual(len(list(backup_dir.glob("config.toml.*.bak"))), 1)
        self.assertEqual(len(list(backup_dir.glob("hooks.json.*.bak"))), 0)
        self.assertEqual(
            len([path for path in backup_dir.glob("hooks.*.bak") if path.is_dir()]),
            0,
        )

    def test_cursor_replace_preserves_unowned_hooks_and_unrelated_files(self) -> None:
        mcp_file = self.home / ".cursor" / "mcp.json"
        mcp_file.parent.mkdir(parents=True)
        mcp_file.write_text('{"mcpServers":{}}', encoding="utf-8")
        cursor_dir = self.project / ".cursor"
        hooks_dir = cursor_dir / "hooks"
        hooks_dir.mkdir(parents=True)
        (cursor_dir / "hooks.json").write_text('{"version": 1, "hooks": {}}\n', encoding="utf-8")
        rules = cursor_dir / "rules" / "ai-workflow-global.mdc"
        rules.parent.mkdir(parents=True)
        rules.write_text("old rules\n", encoding="utf-8")
        (hooks_dir / "obsolete.py").write_text("obsolete\n", encoding="utf-8")
        unrelated = cursor_dir / "project-owned.txt"
        unrelated.write_text("keep\n", encoding="utf-8")
        backup_dir = self.root / "backup"

        result = self.run_install(
            "cursor-merge",
            "--apply",
            "--mcp-overwrite",
            "--mcp-file",
            str(mcp_file),
            "--project-root",
            str(self.project),
            "--backup-dir",
            str(backup_dir),
            "--replace",
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual((hooks_dir / "obsolete.py").read_text(), "obsolete\n")
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep\n")
        self.assertEqual(len(list(backup_dir.glob("mcp.json.*.bak"))), 1)
        self.assertEqual(len(list(backup_dir.glob("hooks.json.*.bak"))), 1)
        self.assertEqual(
            len([path for path in backup_dir.glob("hooks.*.bak") if path.is_dir()]),
            1,
        )
        self.assertEqual(
            len(list(backup_dir.glob("ai-workflow-global.mdc.*.bak"))),
            1,
        )

    def test_cursor_profile_does_not_write_codex_home(self) -> None:
        sentinel = self.home / ".codex" / "sentinel"
        sentinel.parent.mkdir(parents=True)
        sentinel.write_text("keep", encoding="utf-8")
        mcp_file = self.home / ".cursor" / "mcp.json"
        mcp_file.parent.mkdir(parents=True)
        mcp_file.write_text('{"mcpServers":{}}', encoding="utf-8")

        result = self.run_install(
            "cursor-merge",
            "--apply",
            "--mcp-overwrite",
            "--mem0-url",
            "https://example.test/mem0",
            "--mcp-file",
            str(mcp_file),
            "--project-root",
            str(self.project),
            "--backup-dir",
            str(self.root / "backup"),
            "--replace",
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")
        self.assertFalse((self.project / ".codex").exists())
        self.assertEqual((self.project / "AGENTS.md").read_text(encoding="utf-8"), "project-owned\n")

    def test_repo_root_agents_md_untouched_by_cursor_merge(self) -> None:
        agents = ROOT / "AGENTS.md"
        before = agents.read_text(encoding="utf-8") if agents.is_file() else None
        mcp_file = self.home / ".cursor" / "mcp.json"
        mcp_file.parent.mkdir(parents=True)
        mcp_file.write_text('{"mcpServers":{}}', encoding="utf-8")

        result = self.run_install(
            "cursor-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "https://example.test/mem0",
            "--mcp-file",
            str(mcp_file),
            "--project-root",
            str(self.project),
            "--backup-dir",
            str(self.root / "backup"),
            "--replace",
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        if before is not None:
            self.assertEqual(agents.read_text(encoding="utf-8"), before)

    def test_claude_interactive_mcp_urls_can_be_kept_or_replaced_independently(self) -> None:
        # Why: Claude shares JSON mcpServers merge with Cursor but must label prompts
        # as Claude and preserve unrelated host-state keys in ~/.claude.json.
        target = self.root / "claude.json"
        target.write_text(
            json.dumps(
                {
                    "theme": "keep-me",
                    "mcpServers": {
                        "recallium": {"url": "https://old.example/recallium", "transport": "http"},
                        "mem0": {"url": "https://old.example/mem0", "transport": "http"},
                    },
                }
            ),
            encoding="utf-8",
        )

        result = self.run_mcp_merge(
            "--host",
            "claude",
            "--target",
            str(target),
            "--fragments",
            str(ROOT / "trellis" / "claude" / "mcp" / "servers.json"),
            "--policy",
            "keep",
            "--interactive",
            "--mem0-url",
            "https://new.example/mem0",
            input_text="n\ny\n",
        )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        data = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(data["theme"], "keep-me")
        self.assertEqual(data["mcpServers"]["recallium"]["url"], "https://old.example/recallium")
        self.assertEqual(data["mcpServers"]["mem0"]["url"], "https://new.example/mem0")
        self.assertIn("Existing Claude recallium URL: https://old.example/recallium", result.stderr)
        self.assertIn("Existing Claude mem0 URL: https://old.example/mem0", result.stderr)

    def test_claude_merge_rejects_remote_http_before_mutating_target(self) -> None:
        mcp_file = self.home / ".claude.json"
        original = json.dumps({"numStartups": 7, "mcpServers": {"existing": {"command": "keep"}}}) + "\n"
        mcp_file.write_text(original, encoding="utf-8")

        result = self.run_install(
            "claude-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "http://memory.example.test/mcp",
            "--mcp-file",
            str(mcp_file),
            "--backup-dir",
            str(self.root / "backup"),
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("insecure remote HTTP", result.stderr)
        self.assertEqual(mcp_file.read_text(encoding="utf-8"), original)

    def test_claude_merge_preserves_non_mcp_keys_and_default_backup_root(self) -> None:
        mcp_file = self.home / ".claude.json"
        mcp_file.write_text(
            json.dumps({"theme": "dark", "mcpServers": {}}),
            encoding="utf-8",
        )
        project_claude = self.project / ".claude"
        project_mcp = self.project / ".mcp.json"
        (self.project / "CLAUDE.md").write_text("project-owned-claude\n", encoding="utf-8")
        cursor_sentinel = self.home / ".cursor" / "sentinel"
        cursor_sentinel.parent.mkdir(parents=True)
        cursor_sentinel.write_text("keep-cursor\n", encoding="utf-8")
        codex_sentinel = self.home / ".codex" / "sentinel"
        codex_sentinel.parent.mkdir(parents=True)
        codex_sentinel.write_text("keep-codex\n", encoding="utf-8")

        result = self.run_install(
            "claude-merge",
            "--mcp-overwrite",
            "--mem0-url",
            "https://example.test/mem0",
            "--mcp-file",
            str(mcp_file),
            "--project-root",
            str(self.project),
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("SKIP: Claude merge has no project-scoped steps", result.stdout)
        data = json.loads(mcp_file.read_text(encoding="utf-8"))
        self.assertEqual(data["theme"], "dark")
        self.assertIn("gitnexus", data["mcpServers"])
        self.assertEqual(data["mcpServers"]["mem0"]["url"], "https://example.test/mem0")
        backups = list((self.home / ".claude" / ".ai-workflow-backups").glob("claude.json.*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertFalse(project_claude.exists())
        self.assertFalse(project_mcp.exists())
        self.assertEqual((self.project / "CLAUDE.md").read_text(encoding="utf-8"), "project-owned-claude\n")
        self.assertEqual((self.project / "AGENTS.md").read_text(encoding="utf-8"), "project-owned\n")
        self.assertEqual(cursor_sentinel.read_text(encoding="utf-8"), "keep-cursor\n")
        self.assertEqual(codex_sentinel.read_text(encoding="utf-8"), "keep-codex\n")

    def test_claude_only_components_do_not_touch_other_hosts_or_project(self) -> None:
        # Why: Claude recommended path is user-level only — opposite host trees,
        # project .claude/, .mcp.json, and Graphify must remain untouched.
        (self.project / "CLAUDE.md").write_text("project-owned\n", encoding="utf-8")
        cursor_sentinel = self.home / ".cursor" / "keep"
        cursor_sentinel.parent.mkdir(parents=True)
        cursor_sentinel.write_text("cursor\n", encoding="utf-8")
        agents_sentinel = self.home / ".agents" / "keep"
        agents_sentinel.parent.mkdir(parents=True)
        agents_sentinel.write_text("agents\n", encoding="utf-8")
        mcp_file = self.home / ".claude.json"
        mcp_file.write_text(json.dumps({"theme": "dark", "mcpServers": {}}), encoding="utf-8")

        skills = self.run_install(
            "skills",
            "--copy",
            "--target",
            str(self.home / ".claude" / "skills"),
        )
        self.assertEqual(skills.returncode, 0, skills.stderr + skills.stdout)
        config = self.run_install(
            "config",
            "--copy",
            "--target",
            str(self.home / ".claude" / "config"),
        )
        self.assertEqual(config.returncode, 0, config.stderr + config.stdout)
        agents = self.run_install(
            "agents",
            "--apply",
            "--agents-home",
            str(self.home / ".claude"),
            "--document-name",
            "CLAUDE.md",
            "--no-hooks-feature",
        )
        self.assertEqual(agents.returncode, 0, agents.stderr + agents.stdout)
        merge = self.run_install(
            "claude-merge",
            "--mcp-overwrite",
            "--recallium-url",
            "https://example.test/recallium",
            "--mem0-url",
            "https://example.test/mem0",
            "--mcp-file",
            str(mcp_file),
        )
        self.assertEqual(merge.returncode, 0, merge.stderr + merge.stdout)

        self.assertTrue((self.home / ".claude" / "skills" / "memory" / "SKILL.md").is_file())
        self.assertTrue((self.home / ".claude" / "config").is_dir())
        self.assertTrue((self.home / ".claude" / "CLAUDE.md").is_file())
        self.assertFalse((self.home / ".claude" / "skills" / "graphify").exists())
        data = json.loads(mcp_file.read_text(encoding="utf-8"))
        self.assertEqual(data["theme"], "dark")
        self.assertIn("recallium", data["mcpServers"])
        self.assertFalse((self.project / ".claude").exists())
        self.assertFalse((self.project / ".mcp.json").exists())
        self.assertEqual((self.project / "CLAUDE.md").read_text(encoding="utf-8"), "project-owned\n")
        self.assertEqual(cursor_sentinel.read_text(encoding="utf-8"), "cursor\n")
        self.assertEqual(agents_sentinel.read_text(encoding="utf-8"), "agents\n")
        profile_src = (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
        # install_profile_claude body must not invoke graphify
        start = profile_src.index("install_profile_claude()")
        end = profile_src.index("interactive_main()")
        self.assertNotIn("graphify", profile_src[start:end])

    def test_agents_document_name_and_no_hooks_for_claude(self) -> None:
        agents_home = self.home / ".claude"
        agents_home.mkdir(parents=True)
        (self.project / "CLAUDE.md").write_text("project-owned\n", encoding="utf-8")

        result = self.run_install(
            "agents",
            "--apply",
            "--agents-home",
            str(agents_home),
            "--document-name",
            "CLAUDE.md",
            "--no-hooks-feature",
            "--backup-dir",
            str(self.root / "backup"),
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        installed = agents_home / "CLAUDE.md"
        self.assertTrue(installed.is_file())
        self.assertIn("AI 工作原则", installed.read_text(encoding="utf-8"))
        self.assertFalse((agents_home / "config.toml").exists())
        self.assertFalse((agents_home / "AGENTS.md").exists())
        self.assertEqual((self.project / "CLAUDE.md").read_text(encoding="utf-8"), "project-owned\n")
        self.assertNotIn("UPDATED: config.toml", result.stdout)

    def test_no_args_with_piped_input_still_exits_2_before_agent_menu(self) -> None:
        # Why: non-TTY no-args must fail closed with usage (exit 2) even when stdin
        # has agent tokens — otherwise CI/pipes could accidentally enter the wizard.
        for choice in ("", "4", "1 9", "abc", "3"):
            with self.subTest(choice=choice):
                result = subprocess.run(
                    ["bash", str(ROOT / "scripts" / "install.sh")],
                    cwd=ROOT,
                    text=True,
                    input=f"{choice}\n",
                    capture_output=True,
                    check=False,
                    env=self.env(),
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("Usage:", result.stderr)

    def test_install_sh_exposes_claude_merge_and_multi_select_help(self) -> None:
        text = (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
        self.assertIn("claude-merge", text)
        self.assertIn("parse_agent_selection", text)
        self.assertIn("install_profile_claude", text)
        self.assertIn("Select agents (e.g. 1, 1 3, 1,2,3)", text)
        self.assertNotIn("3) Codex + Cursor", text)
        # Wizard must not reintroduce a pre-merge mem0 URL prompt; merge_host_mcp
        # owns interactive Mem0 collection (bash/PS parity).
        self.assertNotIn("Provide mem0 MCP URL now?", text)

    def test_parse_agent_selection_function(self) -> None:
        # Why: menu contract is whitespace/comma multi-select; exercise the real
        # parse_agent_selection from install.sh so harness copies cannot drift.
        install_sh = (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
        start = install_sh.index("parse_agent_selection() {")
        end = install_sh.index("\n}", start) + 2
        parser_fn = install_sh[start:end]
        harness = self.root / "parse_harness.sh"
        harness.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            f"{parser_fn}\n"
            'case "$1" in\n'
            "  ok)\n"
            '    parse_agent_selection "$2"\n'
            '    printf \'codex=%s cursor=%s claude=%s minimax=%s workbuddy=%s antigravity=%s\\n\' "$want_codex" "$want_cursor" "$want_claude" "$want_minimax" "$want_workbuddy" "$want_antigravity"\n'
            "    ;;\n"
            "  bad)\n"
            '    if parse_agent_selection "$2"; then\n'
            "      exit 0\n"
            "    fi\n"
            "    exit 2\n"
            "    ;;\n"
            "esac\n",
            encoding="utf-8",
        )
        cases = [
            ("1", "codex=1 cursor=0 claude=0 minimax=0 workbuddy=0 antigravity=0"),
            ("1 3", "codex=1 cursor=0 claude=1 minimax=0 workbuddy=0 antigravity=0"),
            ("1,2,3", "codex=1 cursor=1 claude=1 minimax=0 workbuddy=0 antigravity=0"),
            ("2,2", "codex=0 cursor=1 claude=0 minimax=0 workbuddy=0 antigravity=0"),
            ("4", "codex=0 cursor=0 claude=0 minimax=1 workbuddy=0 antigravity=0"),
            ("4,5,5", "codex=0 cursor=0 claude=0 minimax=1 workbuddy=1 antigravity=0"),
            ("6,6", "codex=0 cursor=0 claude=0 minimax=0 workbuddy=0 antigravity=1"),
            ("1,2,3,4,5,6", "codex=1 cursor=1 claude=1 minimax=1 workbuddy=1 antigravity=1"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                result = subprocess.run(
                    ["bash", str(harness), "ok", raw],
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)
        for raw in ("", "7", "1 9", "x"):
            with self.subTest(bad=raw):
                result = subprocess.run(
                    ["bash", str(harness), "bad", raw],
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
