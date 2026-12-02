# Verification & Spec/Standards Review

## Spec Dimension

- **P1-A Explicit MCP placeholders & personal domain removal**:
  - All six host templates (`trellis/codex/mcp/{recallium,mem0}.toml`, `trellis/{cursor,claude,minimax,workbuddy,antigravity}/mcp/servers.json`) now use `__RECALLIUM_URL__` and `__MEM0_URL__`.
  - `scripts/lib/merge_host_mcp.py` and both Bash/PowerShell installer ports accept `--recallium-url` alongside `--mem0-url`, preserve existing user URLs, prompt per-server in TTY mode, and skip unconfigured remote servers on fresh installs.
  - Zero occurrences of `59005046.xyz` remain in `trellis/`, `scripts/`, `skills/`, `agents/`, `config/`, `README.md`, `CHANGELOG.md`, or `.trellis/spec/`.
- **P1-B Managed Block global rules**:
  - Added stdlib helper `scripts/lib/render_agents_doc.py` shared by `scripts/install-agents.sh` and `scripts/install-agents.ps1`.
  - Wraps package instructions in `<!-- AI-WORKFLOW:START -->` / `<!-- AI-WORKFLOW:END -->` for `AGENTS.md`, `CLAUDE.md`, and `CODEBUDDY.md`, preserving custom user instructions outside the block, upgrading unmodified legacy installs cleanly, failing closed on malformed/duplicate markers before backup or write, and returning `UNCHANGED` without creating redundant `.bak` files when up to date.
  - Antigravity `--antigravity-rule` remains a standalone `rules/ai-workflow-global.md` file with `trigger: always_on`.
- **P2 Installer convergence & CI**:
  - `scripts/install-claude-merge.{sh,ps1}` now delegate to `scripts/install-json-mcp.{sh,ps1} claude`, removing ~350 lines of duplicated code and unused `rollback_mcp`, while preserving `CLAUDE_MCP_FILE`, `--project-root`/`--skip-project` compatibility notices, and `~/.claude/.ai-workflow-backups`.
  - Atomic timestamped MCP backup moved on-demand into `scripts/lib/merge_host_mcp.py` (`--backup-dir`, `--backup-name`, `--backup-path-file`), creating zero backups on `UNCHANGED` runs while preserving rollback capability for Codex/Cursor downstream hook failures.
  - Added unified Python interpreter resolution (`install_lib_python` / `Resolve-InstallLibPython`) honoring `AI_WORKFLOW_PYTHON`, preserving Bash test function shims, and falling back to `VIRTUAL_ENV` / repo `.venv` when system `python3` lacks `PyYAML`.
  - `.github/workflows/ci.yml` (`windows-ps-install`) replaced its hardcoded 8-suite whitelist with `python scripts/validate-all-skills.py` and `python -m unittest discover -s tests -v`; POSIX-only Bash test classes carry explicit `os.name == "nt"` skips and Windows-safe `pty`/`termios` imports.
- **P3 Skill payload, doc drift & repo hygiene**:
  - Split `skills/humanizer/SKILL.md` (504 lines / 33,628 B -> 84 lines / 8,822 B) with full §1–§26 catalog and examples moved intact to `skills/humanizer/references/patterns.md` (26,715 B).
  - Reconciled stale `config.toml` hooks wording in `README.md` and `trellis/README.zh-CN.md`, updated `CHANGELOG.md` and `.trellis/spec/scripts/{index,installer-contracts}.md`, and sanitized `skills/memory/references/memory-backends.md`.
  - Archived 24 verified completed historical tasks via `task.py archive <name> --no-commit` (preserving `00-bootstrap-guidelines`, `10-06-update-four-host-profiles`, `11-20-install-local-codex`, `11-30-harness-audit-antigravity`, and this active task).
  - Removed `pelican-cycling.html` and leftover empty directories `skills/karpathy-guidelines-zh/` and `skills/release/`.

## Standards Dimension

- Dual Bash/PowerShell changes landed in lockstep; shared logic (`merge_host_mcp.py`, `render_agents_doc.py`) avoids dual-port logic drift.
- GitNexus MCP (`36f4a4e`) reported `LOW` upstream impact on `merge_json_mcp_servers` and `merge_codex_toml`; Bash/PS callers were exhaustively traced from source.
- Spec sync complete: `.trellis/spec/scripts/index.md` and `.trellis/spec/scripts/installer-contracts.md` updated in the same change set.
- Git boundary respected: prior Antigravity baseline was committed separately as `b5fe0af` per user authorization; current optimization changes remain uncommitted in the working tree awaiting user authorization. No live host home directories were modified.

## Executed Checks

| Command / Check | Result |
| --- | --- |
| `bash -n scripts/*.sh` | Passed (0 syntax errors) |
| `.venv/bin/python scripts/validate-all-skills.py` | Passed (all 21 manifest Skills `OK`) |
| `python3 ./.trellis/scripts/task.py validate 12-02-workflow-hardening-optimization` | Passed (`implement.jsonl` 4 entries, `check.jsonl` 3 entries) |
| `git diff --check` | Passed (0 whitespace/conflict issues) |
| `.venv/bin/python -m unittest discover -s tests -v` (without `.venv/bin` on `PATH`) | Passed: **340 tests run in 70.664s, 251 passed, 89 skipped, 0 failures/errors** |
| Isolated temp-HOME Bash end-to-end smoke (`agents` Managed Block + idempotent `UNCHANGED`, `claude-merge` with `--recallium-url`/`--mem0-url` + on-demand backup) | Passed |
| `grep -rn "59005046.xyz"` across `trellis/`, `scripts/`, `skills/`, `agents/`, `config/`, `README.md`, `CHANGELOG.md`, `.trellis/spec/` | 0 occurrences |

## Uncovered Boundaries

- `pwsh` (PowerShell 7+) is not installed on this macOS host, so the 89 skipped unit tests correspond to PowerShell runtime and Windows-only tests. PowerShell changes were verified via shared Python unit tests, source-contract assertions (`test_install_entry_ps.py`, `test_install_merge_ps.py`), and static review, and remain subject to `windows-latest` CI execution.
- Live user-home installations (`~/.codex`, `~/.claude`, `~/.gemini`, etc.) were not modified.
