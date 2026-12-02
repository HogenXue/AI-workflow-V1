# Implementation Plan

1. **Validate planning artifacts & activate task**
   - Curate `implement.jsonl` and `check.jsonl`, run `task.py validate 12-02-workflow-hardening-optimization`, and activate with `task.py start`.
2. **P1-A: Full-host explicit MCP placeholders (`__RECALLIUM_URL__` / `__MEM0_URL__`)**
   - Update `tests/test_mcp_defaults.py` (RED) to assert placeholder templates, explicit `--recallium-url` / `--mem0-url`, zero `59005046.xyz` defaults, and existing URL preservation.
   - Update all 6 host MCP fragments under `trellis/*/mcp/`, `scripts/lib/merge_host_mcp.py`, and Bash/PS wrappers (`install-codex-merge`, `install-cursor-merge`, `install-json-mcp`, `install.sh`, `install.ps1`).
   - Run targeted MCP tests (GREEN).
3. **P1-B: Managed Block global rules (`install-agents`)**
   - Add tests for managed block creation, custom rule preservation across refreshes, legacy identical upgrade, malformed marker rejection, and no-op unchanged behavior.
   - Implement `scripts/lib/render_agents_doc.py` and integrate into `scripts/install-agents.sh` & `scripts/install-agents.ps1`.
   - Update existing exact-bytes tests where appropriate and run agent/preservation tests (GREEN).
4. **P2: Installer convergence, on-demand MCP backups, Python resolver, Windows CI**
   - Move atomic MCP backup-on-change into `merge_host_mcp.py` (`--backup-dir`/`--backup-name`/`--backup-path-file`) and wire rollback in Codex/Cursor merge scripts.
   - Merge `claude` support into `install-json-mcp.{sh,ps1}` and convert `install-claude-merge.{sh,ps1}` into thin wrappers.
   - Add unified Python resolution in `install-lib.{sh,ps1}` and switch all installer scripts to use it.
   - Update `.github/workflows/ci.yml` Windows job to run full `unittest discover -s tests -v` and ensure POSIX-only tests skip cleanly on Windows.
   - Run installer, backup, preservation, and wizard tests (GREEN).
5. **P3-A: Humanizer split & doc drift reconciliation**
   - Split `skills/humanizer/SKILL.md` -> `skills/humanizer/references/patterns.md`.
   - Update `README.md`, `trellis/README.zh-CN.md`, `CHANGELOG.md`, `skills/memory/references/memory-backends.md`, and `.trellis/spec/scripts/installer-contracts.md`.
   - Run `scripts/validate-all-skills.py` and grep-verify zero `59005046.xyz` in public artifacts.
6. **P3-B: Historical task archive (`--no-commit`) & repo cleanup**
   - Inspect historical `in_progress` tasks under `.trellis/tasks/`, archive verified completed historical tasks with `--no-commit` (preserving `11-20-install-local-codex` and `12-02-workflow-hardening-optimization`).
   - Remove `pelican-cycling.html`, `skills/karpathy-guidelines-zh/`, and `skills/release/`.
7. **Final quality gate (`trellis-check`)**
   - Run `python scripts/validate-all-skills.py`, `python -m unittest discover -s tests -v`, `bash -n scripts/*.sh`, isolated temporary-home smoke checks, and check Spec/Standards dimensions.
   - Record verification results and remaining platform limitations (local absence of `pwsh`) in `verification.md`.
