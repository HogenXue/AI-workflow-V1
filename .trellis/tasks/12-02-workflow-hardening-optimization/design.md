# Design: Workflow hardening, MCP placeholders, managed rules, and repo cleanup

## Impact analysis summary

- GitNexus MCP (`AI-workflow-V1`, indexed at `36f4a4e`, 1 commit behind `b5fe0af`) reported `LOW` upstream impact for `merge_json_mcp_servers` (direct callers: `merge_cursor_json`, `main`) and `merge_codex_toml` (direct caller: `main`).
- GitNexus does not index Bash/PowerShell call graphs; full source grep traced all callers across `scripts/install*.sh`, `scripts/install*.ps1`, and `tests/`.

## 1. Symmetric MCP explicit placeholders (`__RECALLIUM_URL__` / `__MEM0_URL__`)

- **Templates**:
  - `trellis/codex/mcp/recallium.toml`: `url = "__RECALLIUM_URL__"`
  - `trellis/codex/mcp/mem0.toml`: `url = "__MEM0_URL__"`
  - `trellis/{cursor,claude,minimax,workbuddy}/mcp/servers.json`: `recallium.url = "__RECALLIUM_URL__"`, `mem0.url = "__MEM0_URL__"`
  - `trellis/antigravity/mcp/servers.json`: `recallium.serverUrl = "__RECALLIUM_URL__"`, `mem0.serverUrl = "__MEM0_URL__"`
- **Merge engine (`scripts/lib/merge_host_mcp.py`)**:
  - Add `--recallium-url` CLI flag alongside `--mem0-url`.
  - Generalize placeholder handling with `SERVER_PLACEHOLDERS = {"recallium": "__RECALLIUM_URL__", "mem0": "__MEM0_URL__"}`.
  - For any placeholder-backed server:
    - Existing URL + `--mcp-keep` (non-interactive): keep existing entry verbatim (`KEEP`).
    - Existing URL + `--interactive`: show existing URL, default keep; if user chooses replace, use supplied CLI override URL or prompt for a new URL and validate transport.
    - Missing entry: use supplied CLI override URL; if absent and `--interactive`, prompt `Add <Host> <server> URL now? [y/N]:` and read/validate URL when accepted; otherwise print `SKIP: <section>.<server> (pass --<server>-url or answer TTY prompt)` and skip without writing.
    - Existing entry + `--mcp-overwrite` + no URL override (non-interactive): keep existing valid entry rather than clobbering it with a placeholder or failing silently (or print `SKIP` / `KEEP` clearly). Wait: let's define this cleanly — when `exists` and `policy == "overwrite"` and no override URL is provided for a placeholder server, skip overwriting that entry (`SKIP: <section>.<server> (pass --<server>-url or answer TTY prompt)`) so existing config is never corrupted.
- **Shell wrappers**:
  - Add `--recallium-url URL` across `install-codex-merge.{sh,ps1}`, `install-cursor-merge.{sh,ps1}`, `install-json-mcp.{sh,ps1}` (serving `claude`, `minimax`, `workbuddy`, `antigravity`), and `install.{sh,ps1}` profiles.

## 2. On-demand atomic MCP backups

- Currently `install-codex-merge`, `install-cursor-merge`, `install-claude-merge`, and `install-json-mcp` unconditionally copy `<target>` to `<backup-dir>` before invoking `merge_host_mcp.py`, creating redundant `.bak` files even when `merge_host_mcp.py` prints `UNCHANGED`.
- Move MCP backup execution into `scripts/lib/merge_host_mcp.py` via optional flags `--backup-dir PATH`, `--backup-name NAME`, and `--backup-path-file PATH`:
  - Uses cross-platform exclusive lock file creation (`os.open(..., O_CREAT | O_EXCL | O_WRONLY)`) + private staging directory in `backup_dir` + atomic `os.replace`, matching the exact `<name>.<UTC timestamp>[.<n>].bak` naming, collision avoidance, and nested-backup rejection rules from `installer-contracts.md`.
  - In `--dry-run`: when `changed` and target exists, print `DRY-RUN: backup would use <backup_dir>/<backup_name>.<UTC timestamp>.bak`; when not `changed`, do not claim a backup will be created.
  - In apply mode: only if `changed` and target already exists (file or symlink), create backup before `write_atomic(target, ...)`, emit `BACKUP: <path>`, and write the exact backup path into `--backup-path-file` if supplied.
  - Outer scripts (`install-codex-merge`, `install-cursor-merge`) read `--backup-path-file` so `rollback_mcp` can still restore the exact original target if later hook/project steps fail, and if `merge_host_mcp.py` made no change (no backup created, file already existed), `mcp_mutated` stays `0` so nothing unnecessary is touched.

## 3. Managed Block global rules (`scripts/lib/render_agents_doc.py`)

- Add a dependency-free stdlib Python helper `scripts/lib/render_agents_doc.py` shared by `install-agents.sh` and `install-agents.ps1`.
- Markers:
  - `<!-- AI-WORKFLOW:START -->`
  - `<!-- AI-WORKFLOW:END -->`
- Behavior:
  - `--antigravity-rule`: unchanged — renders frontmatter (`trigger: always_on`, `description: AI-workflow instructions`) + raw `agents/AGENTS.global.md` into `rules/ai-workflow-global.md`.
  - Document mode (`AGENTS.md`, `CLAUDE.md`, `CODEBUDDY.md`):
    1. Target does not exist (or symlink replaced): write managed block wrapping `agents/AGENTS.global.md`.
    2. Target exists and contains valid single `START` before `END`: replace only the managed block region; preserve all text before `START` and after `END` verbatim.
    3. Target exists with malformed markers (unpaired marker, reversed order, or duplicate markers): fail closed with `ERROR: malformed AI-WORKFLOW managed block markers in <target>` and exit `1` before creating backups or mutating the file.
    4. Target exists without markers:
       - If stripped content matches `agents/AGENTS.global.md` stripped content (legacy unmodified install): upgrade cleanly to the managed block without duplicating content.
       - Otherwise (contains custom user instructions): write managed block followed by a blank line and the preserved original user content, printing `NOTE: preserved existing custom instructions outside AI-WORKFLOW managed block`.
    5. If computed output bytes equal existing target bytes: print `UNCHANGED: <target>` without creating redundant `.bak` files! Otherwise back up first (via existing `install_lib_backup_file` / `Install-LibBackupFile`) and atomically write.

## 4. Installer convergence & unified Python resolution

- **Claude merge convergence**:
  - Extend `scripts/install-json-mcp.{sh,ps1}` to support `claude` host:
    - Default target: `${CLAUDE_MCP_FILE:-$HOME/.claude.json}`
    - Default backup dir: `$HOME/.claude/.ai-workflow-backups`
    - Default backup name: `claude.json`
    - Compat messages for `--project-root` (`SKIP: Claude merge has no project-scoped steps (project .claude/ is Trellis-managed)`) and `--skip-project` (`SKIP: --skip-project ignored (Claude merge is user-level MCP only)`), plus usage mentioning `user-level MCP only`.
  - Reduce `scripts/install-claude-merge.{sh,ps1}` to 3–4 line thin wrappers invoking `install-json-mcp.{sh,ps1} claude "$@"`, eliminating ~350 lines of duplicated code and unused `rollback_mcp`.
- **Unified Python resolution**:
  - Bash (`install-lib.sh`): add `install_lib_python [require_yaml]` helper:
    1. If `AI_WORKFLOW_PYTHON` is set, use it verbatim.
    2. If `python3` is a shell function (`type -t python3 == function`), return `python3` (preserves test shims like CRLF tests).
    3. Otherwise check `python3`, `python`, and repo `$root_dir/.venv/bin/python3` / `.venv/Scripts/python.exe`: when `require_yaml=1`, prefer the first candidate that passes `import yaml`; otherwise first executable found. Fall back to PATH `python3` if none pass so fake test binaries that fail intentionally still execute and report errors as expected.
  - PowerShell (`install-lib.ps1`): add `Resolve-InstallLibPython [-RequireYaml]` mirroring the same priority (`$env:AI_WORKFLOW_PYTHON`, PATH `python`/`python3`, repo `.venv/Scripts/python.exe` / `.venv/bin/python3`), replacing duplicated inline loops across 7 `.ps1` scripts.
- **Windows CI**:
  - Replace hardcoded 8-suite whitelist in `.github/workflows/ci.yml` (`windows-ps-install`) with `python -m unittest discover -s tests -v` (ensuring any POSIX-only tests properly `skipIf`/`skipUnless` on Windows so full discovery runs cleanly on `windows-latest`).

## 5. Humanizer split, doc drift & repo cleanup

- Split `skills/humanizer/SKILL.md` into core workflow/voice/modes/quick-index (~150 lines) + `skills/humanizer/references/patterns.md` (full §1–§24 pattern catalog & before/after examples), linked cleanly via relative markdown link so `validate-all-skills.py` passes with zero warnings.
- Update `README.md`, `trellis/README.zh-CN.md`, `CHANGELOG.md`, `skills/memory/references/memory-backends.md`, and `.trellis/spec/scripts/installer-contracts.md`.
- Audit all 28 `in_progress` directories under `.trellis/tasks/`: archive confirmed completed historical tasks using `python3 ./.trellis/scripts/task.py archive <name> --no-commit`, preserving `11-20-install-local-codex` and our active task `12-02-workflow-hardening-optimization`.
- Remove tracked demo `pelican-cycling.html` and leftover empty directories `skills/karpathy-guidelines-zh/` and `skills/release/`.
