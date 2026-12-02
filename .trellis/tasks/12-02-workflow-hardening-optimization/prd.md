# Workflow hardening, MCP placeholders, managed rules, and repo cleanup

## Goal

Address the confirmed harness audit findings and structural improvements across the AI-workflow-V1 package on top of commit `b5fe0af`:
1. Remove hardcoded personal backend domains (`59005046.xyz`) across all six hosts and unify Recallium/Mem0 on explicit placeholder semantics.
2. Upgrade global rule installation (`install-agents`) to preserve user-authored custom rules via a managed block while keeping Antigravity's standalone rule file.
3. Converge installer maintenance surfaces (`install-claude-merge` into `install-json-mcp`, on-demand MCP backups, unified Python interpreter resolution, and full cross-platform test discovery in Windows CI).
4. Reduce Skill prompt payload (`humanizer`), reconcile documentation/changelog drift, archive verified completed historical tasks (`--no-commit`, preserving `11-20-install-local-codex`), and remove untracked/demo debris.

## Requirements

### P1 — MCP explicit placeholders & Managed Block rules
- Replace hardcoded `59005046.xyz` endpoints in all six host MCP templates (`codex`, `cursor`, `claude`, `minimax`, `workbuddy`, `antigravity`) with explicit placeholders (`__RECALLIUM_URL__`, `__MEM0_URL__`).
- Support symmetric `--recallium-url` and `--mem0-url` flags (and interactive TTY prompts when missing or replacing) in `scripts/lib/merge_host_mcp.py` and both Bash/PowerShell installer entrypoints.
- Existing user-configured URLs must be preserved under `--mcp-keep` and default-keep interactive prompts; fresh installs without explicit URLs must skip the unconfigured remote server rather than writing a personal domain.
- Remove hardcoded personal domain `59005046.xyz` from public docs (`README.md`, `trellis/README.zh-CN.md`, `skills/memory/references/memory-backends.md`, `installer-contracts.md`) and replace with RFC 2606 example domains.
- Update `install-agents.sh` / `install-agents.ps1` (backed by a shared Python helper) to wrap package global guidance inside `<!-- AI-WORKFLOW:START -->` / `<!-- AI-WORKFLOW:END -->` managed markers for `AGENTS.md`, `CLAUDE.md`, and `CODEBUDDY.md`, preserving custom content outside the managed block on refresh and rejecting malformed/duplicate markers safely. Antigravity `--antigravity-rule` keeps its dedicated `rules/ai-workflow-global.md` file.

### P2 — Installer convergence & CI reliability
- Refactor `install-claude-merge.sh` and `install-claude-merge.ps1` into thin wrappers around `install-json-mcp.sh` / `install-json-mcp.ps1`, preserving all existing CLI flags (`--mcp-file`, `--project-root`, `--skip-project`, `--replace`, `--backup-dir`, `--recallium-url`, `--mem0-url`), `CLAUDE_MCP_FILE`, and `~/.claude/.ai-workflow-backups` backup root contracts.
- Make MCP backup creation on-demand: only create timestamped `.bak` files when the merge actually mutates an existing target (`changed == True`), avoiding redundant `.bak` files on `UNCHANGED` (`--mcp-keep`) runs, while preserving backup-before-write atomic safety and outer-component rollback paths for Codex/Cursor.
- Add unified Python interpreter resolution in `install-lib.sh` and `install-lib.ps1` (`AI_WORKFLOW_PYTHON`, PATH `python3`/`python` preserving Bash test shims/functions, fallback to repo `.venv` when system Python lacks required modules).
- Remove hardcoded partial test whitelist in `.github/workflows/ci.yml` (`windows-ps-install`) so Windows CI runs full cross-platform test discovery (`unittest discover -s tests -v`) without silently skipping newly added suites.

### P3 — Skill payload, doc drift & repo hygiene
- Split `skills/humanizer/SKILL.md` (currently ~33.6 KB / 505 lines) by keeping core instructions, voice rules, return modes, and concise pattern catalog in `SKILL.md` and moving detailed examples into `skills/humanizer/references/patterns.md`, passing `validate-all-skills.py`.
- Reconcile doc drift: fix stale `config.toml` `[features].hooks = true` wording in `README.md` and `trellis/README.zh-CN.md`, update `CHANGELOG.md` for 21 skills, Antigravity, and current changes, and update `.trellis/spec/scripts/installer-contracts.md`.
- Inspect the 28 historical `in_progress` task directories under `.trellis/tasks/`, archive verified completed historical tasks via `task.py archive <name> --no-commit` while preserving `11-20-install-local-codex` and any genuinely unfinished tasks.
- Remove unrelated demo file `pelican-cycling.html` and leftover empty directories (`skills/karpathy-guidelines-zh/`, `skills/release/`).

## Constraints & Boundaries
- Do not modify live user home directories (`~/.codex`, `~/.claude`, `~/.gemini`, etc.); all installer tests run in isolated temporary directories.
- Do not execute `git commit` or `git push` for this optimization task unless separately authorized.
- Keep `11-20-install-local-codex` untouched.
- Update both Bash and PowerShell ports in lockstep and disclose any platform runtime check unavailable locally (e.g., `pwsh` absent on this host).

## Acceptance Criteria
- [x] Zero occurrences of `59005046.xyz` remain in templates, scripts, tests, specs, and public docs (except historical task logs if any).
- [x] All 6 host templates use `__RECALLIUM_URL__` and `__MEM0_URL__`; `--recallium-url` and `--mem0-url` work symmetrically across TOML/JSON merge and Bash/PS installers, preserving existing URLs and skipping unconfigured fresh remote entries.
- [x] `install-agents` updates only the `AI-WORKFLOW` managed block, preserves custom user instructions outside the block, upgrades legacy identical template files cleanly, and rejects malformed markers before mutation.
- [x] `install-claude-merge.{sh,ps1}` delegates cleanly to `install-json-mcp.{sh,ps1}` with full CLI/backup-root parity.
- [x] MCP `--mcp-keep` runs that produce `UNCHANGED` create zero `.bak` files; mutating runs still create atomic timestamped `.bak` files before write and support rollback on downstream hook failure.
- [x] Unified Python resolver picks `.venv` when system `python3` lacks `PyYAML`, honors `AI_WORKFLOW_PYTHON`, and keeps existing test shims working.
- [x] `.github/workflows/ci.yml` Windows job discovers the full test suite cleanly.
- [x] `skills/humanizer/SKILL.md` is trimmed with examples in `references/patterns.md` and `validate-all-skills.py` passes cleanly.
- [x] `README.md`, `trellis/README.zh-CN.md`, `CHANGELOG.md`, and `installer-contracts.md` match actual code behavior.
- [x] Verified completed historical tasks are archived with `--no-commit` (`11-20-install-local-codex` preserved); `pelican-cycling.html` and empty legacy skill dirs are removed.
- [x] `validate-all-skills.py`, full `unittest` suite, and Bash syntax checks pass; Spec/Standards review is recorded.
