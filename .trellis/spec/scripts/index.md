# Scripts / Installer Guidelines

> Contracts for `scripts/install*.sh` / `scripts/install*.ps1`, host profile mapping, and project-scoped install safety.

---

## Overview

This layer covers the AI-workflow installer surface: interactive `install.sh` / `install.ps1`,
Codex/Cursor/Claude/MiniMax Code/WorkBuddy/Antigravity profile pairing, MCP merge, and explicit project-root rules. Load these specs before
changing installer scripts, merge helpers, or packaged templates under `trellis/codex/` /
`trellis/cursor/` / `trellis/claude/` / `trellis/minimax/` / `trellis/workbuddy/` / `trellis/antigravity/`.

**Dual implementation**: bash (`install*.sh`) is the macOS/Linux entry; PowerShell 7+ (`pwsh`,
`install*.ps1` + `install.cmd`) is the Windows-native peer. Behavioral contracts are shared; when a
contract changes, update **both** implementations in the same change set (or record an explicit
exemption). CI runs bash install tests on ubuntu/macos and PS install tests on `windows-latest`.

---

## Guidelines Index

| Guide | Description | Status |
|-------|-------------|--------|
| [Installer Contracts](./installer-contracts.md) | CLI signatures, project-root resolution, profile pairing, MCP merge, Windows/PS notes | Active |

---

## Pre-Development Checklist

Before changing installer or host-merge code:

- [ ] Read [Installer Contracts](./installer-contracts.md) — especially project-root and profile tables
- [ ] Confirm whether the change touches **global** vs **project-scoped** writes
- [ ] Confirm Codex vs Cursor vs Claude target paths (do not directory-copy between hosts)
- [ ] Confirm interactive (`TTY`, no args) vs non-interactive (`--project-root` / `--skip-project`) paths
- [ ] If the change alters a behavioral contract, plan updates for **both** bash and PowerShell ports
- [ ] Plan tests: bash `tests/test_install*.py` and/or PS `tests/test_install_*_ps.py` for new flags or skip/conflict behavior

---

## Quality Check

- [ ] Project-scoped paths never use silent `git rev-parse --show-toplevel` (or Windows equivalent)
- [ ] Selected profile only writes its own host tree; never deletes the other host
- [ ] Cursor rules land in `.cursor/rules/*.mdc`; Claude global rules land in `~/.claude/CLAUDE.md`; installer never rewrites repo-root `AGENTS.md` / `CLAUDE.md`
- [ ] MCP format matches host; HTTP is limited to the exact loopback hosts and explicit RFC1918/ULA CIDRs in Installer Contracts; public, non-loopback DNS and other special-use HTTP hosts are rejected
- [ ] Claude merge delegates through `install-json-mcp` targeting `~/.claude.json` `mcpServers` only and preserves other JSON keys; MCP backups are created on-demand only when mutations occur
- [ ] All six host templates use explicit remote placeholders (`__RECALLIUM_URL__` / `__MEM0_URL__`) with zero hardcoded personal domains
- [ ] `install-agents` updates only the `AI-WORKFLOW` managed block for `AGENTS.md` / `CLAUDE.md` / `CODEBUDDY.md`, preserving custom user instructions outside the block
- [ ] MiniMax/WorkBuddy use native `type` fields and supported home/file precedence; preview creates no files
- [ ] Antigravity uses `serverUrl`, a dedicated always-on rule, and the shared App/CLI/IDE Skill root
- [ ] Non-TTY `install.sh` / `install.ps1` with no args still exits `2` with usage
- [ ] Contract-affecting edits land in both bash and PS (or an explicit exemption is documented)

---

**Language**: All documentation should be written in **English**.
