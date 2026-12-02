# Installer Contracts

> Executable contracts for interactive multi-agent install and host-specific merge.
> Source of truth verified by `tests/test_install_interactive.py`, `tests/test_install_*_ps.py`,
> and related install tests.

---

## Design Decision: Dual bash / PowerShell implementation

**Context**: macOS/Linux users run bash installers; Windows users need a native peer without
requiring Git Bash.

**Decision**: Maintain **behaviorally equivalent** ports:

| Surface | Entry | Runtime |
|---------|-------|---------|
| Unix | `scripts/install.sh` + `install-*.sh` | Bash |
| Windows | `scripts/install.ps1` + `install-*.ps1`; launcher `scripts/install.cmd` | **PowerShell 7+ only** (`pwsh`) |

- `install.cmd` forwards to `pwsh -File scripts\install.ps1` (not Windows PowerShell 5.1).
- Shared MCP merge logic stays in `scripts/lib/merge_host_mcp.py` for both hosts.
- CLI component names, flags, exit codes, and stable diagnostic prefixes
  (`ERROR:` / `SKIP:` / `BACKUP:` / `INSTALLED:` / `CONFLICT:` / `DRY-RUN:`) must stay aligned.
- **Drift rule**: when an installer contract changes, update bash **and** PowerShell in the same
  change set, or document an explicit exemption in the PR / task notes.
- CI: ubuntu/macos and `windows-latest` run Skill validation (`scripts/validate-all-skills.py`) and
  full unittest discovery (`python -m unittest discover -s tests -v`), with POSIX-only Bash suites
  explicitly skipped on Windows and `pwsh` verified on the runner.

**Symlinks / `--link`**: creating or preserving dangling reparse points on Windows requires
Developer Mode or `SeCreateSymbolicLinkPrivilege`. PS tests that need file symlinks probe privilege
first and **skip with an explicit reason** when unavailable (last resort; CI attempts to enable
Developer Mode). `--link` failure must still rollback and exit non-zero (never silent copy).

---

## Design Decision: Duty mapping, never directory copy

**Context**: Codex, Cursor, and Claude Code use similarly named concepts (skills, rules, hooks, MCP) with different roots and formats.

**Decision**: Install by **profile duty mapping**. Never copy one host’s tree into another host’s tree. Never delete the other host’s directory as part of install.

**Why**: Same names ≠ same runtime contracts. Silent path guesswork installs into the wrong project or breaks Trellis-managed root `AGENTS.md`.

---

## Scenario: Explicit project root

### 1. Scope / Trigger

- Trigger: Any write under a **project** `.codex/` or `.cursor/` (hooks, Cursor rules).
- Infra contract: new/changed flags `--project-root`, `--skip-project`, and shared resolver in `scripts/install-lib.sh` / `scripts/install-lib.ps1`.

### 2. Signatures

```text
install_lib_resolve_project_root <provided_path> <skip_flag:0|1> <interactive:0|1>
  → sets INSTALL_PROJECT_ROOT to absolute path, or "" if skipped
  → exit 1 on invalid path / invalid menu choice

Install-LibResolveProjectRoot -Provided <path> -SkipFlag 0|1 -Interactive 0|1
  → sets $script:InstallProjectRoot (PowerShell peer)

install.sh <codex-merge|cursor-merge|claude-merge> --project-root PATH ...
install.sh <codex-merge|cursor-merge|claude-merge> --skip-project ...
install.sh   # TTY only: menu includes project-root pick (git root = candidate only; Cursor only)

install.ps1 / install.cmd  # same flags and TTY / non-TTY rules
```

### 3. Contracts

| Input | Behavior |
|-------|----------|
| `--project-root PATH` | Use absolute path; must be an existing directory |
| `--skip-project` | Skip project-scoped steps; print `SKIP: ...` |
| TTY interactive, no path | Menu: select git root **as option**, custom path, or skip (**only when Cursor is selected**) |
| Non-interactive, no path, no skip | Skip project-scoped steps; print clear `SKIP` + hint to pass `--project-root` |
| Global-only steps (skills, paired config, host MCP, Codex `~/.codex` AGENTS/hooks feature, Claude `~/.claude/CLAUDE.md`) | Do **not** require a project root |
| `claude-merge` | Accepts `--project-root` / `--skip-project` for wizard compatibility but ignores them (user-level MCP only) |

**Forbidden**: applying `git rev-parse --show-toplevel` (or cwd) without an **explicit** user choice / `--project-root`.

### 4. Validation & Error Matrix

| Condition | Result |
|-----------|--------|
| `--project-root` not a directory | stderr `ERROR: ...`; exit `1` |
| TTY invalid menu choice | stderr `ERROR: invalid project-root choice`; exit `1` |
| Skip / no root | `INSTALL_PROJECT_ROOT=""`; continue global installs |
| Empty custom path on TTY | Skip (not error) |

### 5. Good / Base / Bad Cases

- **Good**: `--project-root /abs/repo` → hooks/rules written only under that repo
- **Base**: non-interactive merge without `--project-root` → MCP/global OK; project steps skipped with message
- **Bad**: silently defaulting to git toplevel when the user did not select it

### 6. Tests Required

- Assert non-interactive without `--project-root` does **not** create project `.codex/` / `.cursor/` hooks/rules
- Assert `--project-root` installs under the given path only
- Assert resolver never treats detected git root as applied unless choice/`--project-root` selects it
- Assertion points: no project files under wrong root; stdout contains `SKIP` / `PROJECT-ROOT` as expected
- PowerShell: covered by `tests/test_install_lib_ps.py` and merge/entry `*_ps.py` modules

### 7. Wrong vs Correct

#### Wrong

```bash
# Silent default — forbidden
project_root="$(git rev-parse --show-toplevel)"
install_hooks "$project_root"
```

#### Correct

```bash
install_lib_resolve_project_root "${provided:-}" "${skip:-0}" "${interactive:-0}" || exit 1
if [[ -z "${INSTALL_PROJECT_ROOT:-}" ]]; then
  # skip project-scoped; continue global
  exit 0   # or return, depending on caller
fi
# write only under "$INSTALL_PROJECT_ROOT"
```

---

## Scenario: Host profile pairing

### 1. Scope / Trigger

- Trigger: Full-profile or component install for one or more agents.
- Cross-host contract: skills root ↔ config root pairing; MCP format; rules vs AGENTS/CLAUDE placement.

### 2. Signatures

```text
install.sh                          # TTY: multi-select agents → full or single component
install.sh skills|agents|config|codex-merge|cursor-merge|claude-merge|minimax-merge|workbuddy-merge|antigravity-merge [options]

install.ps1 / install.cmd           # same interactive + component dispatch (pwsh 7+)

# Profile entrypoints (interactive full install)
install_profile_codex  <project_root_or_empty> <mem0_url_or_empty>
install_profile_cursor <project_root_or_empty> <mem0_url_or_empty>
install_profile_claude <mem0_url_or_empty>
```

### 3. Contracts — profile map

| Profile | Skills | Config (skill defaults) | Host / rules | MCP | Project-scoped |
|---------|--------|-------------------------|--------------|-----|----------------|
| **Codex** | `~/.agents/skills` | `~/.agents/config` (parent of skills root) | `~/.codex` (`AGENTS.md` + hooks feature); **not** root repo `AGENTS.md` for Cursor rules | `~/.codex/config.toml` `[mcp_servers.*]` | User-level hooks under `~/.codex` via `codex-merge` (not silent git-root project install) |
| **Cursor** | `~/.cursor/skills` | `~/.cursor/config` | Project `.cursor/rules/*.mdc` **generated from** `agents/AGENTS.global.md` at install | `~/.cursor/mcp.json` `mcpServers` | `<project>/.cursor/hooks.json` + `hooks/` (requires `--project-root`) |
| **Claude** | `~/.claude/skills` | `~/.claude/config` | User `~/.claude/CLAUDE.md` from `agents/AGENTS.global.md` (`agents --document-name CLAUDE.md --no-hooks-feature`) | `~/.claude.json` `mcpServers` | **None** — installer never writes project `.claude/` or `.mcp.json` |
| **MiniMax Code** | `<dataDir>/skills` | `<dataDir>/config` | `<dataDir>/AGENTS.md` with `--no-hooks-feature` | Native JSON `mcpServers`; `type: stdio/http` | None |
| **WorkBuddy** | `<codebuddyHome>/skills` | `<codebuddyHome>/config` | `<codebuddyHome>/CODEBUDDY.md` with `--no-hooks-feature` | Native JSON `mcpServers`; `type: stdio/http` | None |
| **Antigravity** | `~/.gemini/config/skills` | `~/.gemini/config/config` | `~/.gemini/config/rules/ai-workflow-global.md` | `~/.gemini/config/mcp_config.json`; `command` or `serverUrl` | None |

**Hard rules**:

- Skills and config share a paired root (`~/.agents` / `~/.cursor` / `~/.claude`) because skills resolve `../../config`.
- Codex MCP = TOML fragments under `trellis/codex/mcp/`; Cursor/Claude MCP = JSON under `trellis/cursor/mcp/` and `trellis/claude/mcp/` respectively (duty mapping: no directory-copy between hosts).
- Cursor “AGENTS-like” content → `.cursor/rules/*.mdc` only, **dynamically** from `agents/AGENTS.global.md`.
- Claude global rules → `~/.claude/CLAUDE.md` only; never rewrite project-root `CLAUDE.md` / `AGENTS.md`.
- Installer **never** rewrites Trellis / project root `AGENTS.md`.
- Do not install global `~/.codex/hooks.json` as a mistaken project path; Codex hooks install at user scope under `~/.codex` per `codex-merge`.
- Codex context hooks retain the Unix Bash command and provide a `commandWindows` native
  Python override. Both installers distribute `hooks/session-start.py`; installed overrides
  quote its absolute path. Windows execution must not depend on WSL or Git Bash. The helper
  resolves Trellis from the session directory or its ancestors and propagates context errors.
  Verify the installed command actually runs from a nested project and a home path with spaces
  (`tests/test_install_codex_hook_ps.py`); file existence is not runtime acceptance.
- Claude recommended full install does **not** install Graphify (same as Cursor).
- Claude MCP default backup-dir is `~/.claude/.ai-workflow-backups` even when the MCP file is `~/.claude.json`.
- Multi-select runs selected profiles sequentially; never delete the other host’s files.

### MiniMax Code / WorkBuddy native user configuration

- MiniMax data root: `MINIMAX_DATA_DIR`, then `MAVIS_DATA_DIR`, then `~/.minimax`.
  Component override: `--minimax-home PATH`. Use existing `mcp.json`, otherwise
  existing `mcp/mcp.json`; create `mcp.json` only when neither exists.
- WorkBuddy reads CodeBuddy-compatible user configuration. Root:
  `CODEBUDDY_CONFIG_DIR`, otherwise `~/.codebuddy`; component override:
  `--workbuddy-home PATH`. Select first existing `.mcp.json`, then `mcp.json`,
  then `~/.codebuddy.json` for the default root. A custom root stays isolated;
  use `--mcp-file` to deliberately select a different legacy file.
- Current MCP file-priority documentation supersedes the older directory overview
  that lists `mcp.json` as the canonical CodeBuddy filename.
- `minimax-merge` / `workbuddy-merge` are equivalent Bash/PowerShell components
  using shared `install-json-mcp` drivers and host-native fragments.
- Preview creates no files/directories/backups. Reject non-regular targets,
  symlinks and package-fragment targets before any write. Backups are timestamped
  under the resolved host home's `.ai-workflow-backups` by default.
- Malformed JSON or a non-object `mcpServers` is an error; never silently replace
  it with an empty object. Existing unrelated JSON keys and servers are retained.
- Full profiles install the manifest Skills and paired defaults, canonical global
  instructions and MCP. Preserve native `config.yaml` / `settings.json`. No
  guessed hooks, Graphify Skill, application install or project initialization.
- Wizard choices: `4=MiniMax Code`, `5=WorkBuddy`; duplicates ignored and profiles
  run sequentially with the existing failure-stop contract.
- Evidence: `tests/test_install_new_hosts.py` (native components and real full
  profiles in temporary homes), `tests/test_install_wizard.py` (routing/failures).

References: https://github.com/MiniMax-AI/minimax-code ;
https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Setting ;
https://www.codebuddy.cn/docs/cli/mcp ; https://www.codebuddy.cn/docs/cli/env-vars .

### Antigravity App, CLI and IDE

- Wizard choice `6` uses the common Antigravity customization root at `~/.gemini/config`.
  The nested `config/` directory remains paired with `skills/` for package helpers.
- `agents --antigravity-rule` renders the canonical template as `rules/ai-workflow-global.md`
  with `trigger: always_on`. The rule is additive to standalone user instructions
  and other rules. `--agents-home` selects a different customization root.
- `antigravity-merge` uses the shared JSON driver. It accepts `--antigravity-home` for
  an alternate root, `--mcp-file` for an exact target and `--backup-dir` for a custom
  backup directory. Defaults place backups in the customization root's
  `.ai-workflow-backups/` directory. Both component previews leave the filesystem untouched.
- Write exactly one MCP transport selector per managed entry. Local GitNexus uses
  `command` and `args`. Remote entries use `serverUrl`. Recognize the native `url`
  alias and preserve the complete existing server when kept. A confirmed remote
  change replaces the endpoint and preserves other settings such as headers.
  Mem0 requires `--mem0-url` or an address entered in the TTY wizard.
- `audit-skills --host antigravity` scans direct Skill directories in the shared root,
  `~/.gemini/antigravity-cli/skills`, `~/.gemini/skills` and
  `~/.gemini/antigravity/skills`. `--require-complete` requires the shared root for
  coverage across App, CLI and IDE.
- Regression evidence covers real installation components in isolated homes in
  `test_install_new_hosts.py`, wizard dispatch in `test_install_wizard.py`, native
  URL replacement in `test_mcp_native_formats.py` and Skill audit in
  `test_skill_catalog.py`.

References · [Customization discovery](https://antigravity.google/docs/customization-discovery/) ·
[Rules](https://antigravity.google/docs/rules) · [MCP](https://antigravity.google/docs/mcp).

### 4. Validation & Error Matrix

| Condition | Result |
|-----------|--------|
| Unknown agent / component | Usage + exit `2` |
| MCP key conflict + policy `ask` | `CONFLICT: ...` stderr; exit `2` (need `--mcp-keep` / `--mcp-overwrite`) |
| Existing project hooks/rules without `--replace` (non-interactive) | `CONFLICT: ...`; exit `1` |
| Packaged `recallium` / `mem0` fragment without `--recallium-url` / `--mem0-url` | All six host templates use explicit placeholders (`__RECALLIUM_URL__`, `__MEM0_URL__`); fresh installs skip unconfigured remote servers unless supplied via CLI flag or TTY prompt, while existing user URLs remain preserved |

### 5. Good / Base / Bad Cases

- **Good**: Codex-only full install writes `~/.agents/*` + `~/.codex` MCP; leaves `~/.cursor` / `~/.claude` untouched
- **Good**: Claude-only writes `~/.claude/{skills,config,CLAUDE.md}` + `~/.claude.json`; no project `.claude/` / `.mcp.json`; no Graphify
- **Base**: multi-select writes each selected profile under its own tree
- **Bad**: Copying `.cursor/rules` into Claude/Codex, or overwriting repo-root `AGENTS.md` / `CLAUDE.md`

### 6. Tests Required

- Single-profile install: assert opposite host trees unchanged
- Multi-select: assert selected profiles receive expected markers
- Cursor/Claude merge with existing project `AGENTS.md` / `CLAUDE.md`: assert file content unchanged
- MCP: Codex path contains `[mcp_servers.]`; Cursor/Claude path is JSON `mcpServers` (Claude preserves non-MCP keys in `~/.claude.json`)
- Assertion points: path presence/absence, document hash/content, conflict exit codes

### 7. Wrong vs Correct

#### Wrong

```text
# Directory copy anti-pattern
cp -R ~/.cursor/skills ~/.claude/skills
# Cursor rules dumped into Codex / root AGENTS
cp .cursor/rules/* ~/.codex/rules/
echo "..." >> "$PROJECT/AGENTS.md"   # installer must not do this
```

#### Correct

```text
Codex:  skills→~/.agents/skills  config→~/.agents/config  MCP→config.toml  docs→~/.codex/AGENTS.md
Cursor: skills→~/.cursor/skills  config→~/.cursor/config  MCP→mcp.json     project→.cursor/{rules/*.mdc,hooks*}
Claude: skills→~/.claude/skills  config→~/.claude/config  MCP→~/.claude.json  docs→~/.claude/CLAUDE.md
```

---

## Scenario: Interactive `install.sh` / `install.ps1` multi-select

### 1. Scope / Trigger

- Trigger: `bash scripts/install.sh` or `pwsh -File scripts/install.ps1` with **no args**.
- UX contract: TTY wizard vs non-TTY hard fail.

### 2. Signatures

```text
install.sh / install.ps1 / install.cmd   # no args
  TTY:     interactive_main → exit 0 (or 2 on invalid choice)
  non-TTY: usage on stderr → exit 2

Interactive choices:
  agents: multi-select numbers — 1=Codex | 2=Cursor | 3=Claude | 4=MiniMax Code | 5=WorkBuddy | 6=Antigravity
          (e.g. `1`, `1 3`, `1,2,3`; whitespace or comma separated; duplicates ignored)
  mode:   1=recommended full | 2=single component
  then:   explicit project-root menu only when Cursor is selected
```

### 3. Contracts

| Mode | Behavior |
|------|----------|
| Full install | Confirmation summary → dependency bootstrap → `install_profile_*` for each selected agent |
| Single component | One of `deps\|skills\|graphify\|agents\|config\|codex-merge\|cursor-merge\|claude-merge`; merge components get `--project-root` or `--skip-project` + `--interactive` |
| Component CLI (args present) | Unchanged dispatch; still compatible with existing flags |

### 4. Validation & Error Matrix

| Condition | Result |
|-----------|--------|
| No args + stdin not a TTY | Usage; exit `2` |
| Invalid agent choice | `ERROR: invalid agent choice`; exit `2` |
| Unknown single-component name | `ERROR: unknown component`; exit `2` |
| User declines “Proceed?” | `Aborted.`; exit `0` |

### 5. Good / Base / Bad Cases

- **Good**: TTY choice `1 3` runs Codex then Claude profiles; project-root asked only if Cursor is selected
- **Base**: piped/non-TTY install with no args → exit `2` (CI-safe)
- **Bad**: Treating non-TTY empty args as “default full install” or auto-picking git root
- **Bad**: Old fixed menu `3 = Codex+Cursor` without multi-select / Claude

### 6. Tests Required

- `install.sh` / `install.ps1` with stdin not a TTY and no args → exit code `2` and usage text
- Interactive paths covered via scripted input or component-level flags (`--project-root` / `--skip-project`)
- Assertion points: exit code, stderr usage, no unintended project writes

### 7. Wrong vs Correct

#### Wrong

```bash
# Non-TTY empty args silently installing everything
if (($# == 0)); then install_everything; fi
```

#### Correct

```bash
if (($# == 0)); then
  if [[ ! -t 0 ]]; then usage; exit 2; fi
  interactive_main
  exit 0
fi
```

---

## Common Mistake: Silent git toplevel

**Symptom**: Hooks/rules appear in an unexpected repository (or the wrong monorepo package root).

**Cause**: Using `git rev-parse --show-toplevel` as an implicit default.

**Fix / Prevention**: Always go through `install_lib_resolve_project_root` / `Install-LibResolveProjectRoot` or require `--project-root` / explicit skip.

---

## Convention: Conflict handling

**What**: TTY prompts for replace/overwrite; non-interactive uses flags (`--mcp-keep` / `--mcp-overwrite`, `--replace`).

**Why**: Host MCP and project hooks must not be silently destroyed.

**Related**: Backup before overwrite via `install_lib_backup_file` / `Install-LibBackupFile`; MCP writes are atomic (`merge_host_mcp.py`).

## Convention: Wizard input and component failure boundaries

- In PowerShell interpolated prompts, delimit a variable before adjacent punctuation that can
  belong to its name: `${codexHome}?` / `${proj}?`, not `$codexHome?` / `$proj?`. StrictMode treats
  the latter as an unset variable. Cover existing-target interactive confirmations with both No
  and Yes; fresh-target and non-interactive checks do not exercise those branches. Bash's existing
  variable punctuation boundaries need no corresponding change.

- The mode menu accepts `1`, `2`, or an empty line (default `1`). Invalid input and EOF
  exit `2` before project-root selection or component execution.
- Bash and PowerShell run components in separate processes. PowerShell launches its current
  `pwsh` executable under `$PSHOME` with `-NoProfile -File`, then checks the exit code immediately.
  Avoid .NET 6-only APIs such as `Environment.ProcessPath` or `FileSystemInfo.ResolveLinkTarget`
  while the declared minimum remains PowerShell 7.0. A nonzero component
  status stops all subsequent components/profiles, suppresses `Done.`, and propagates unchanged
  through the entrypoint and CMD launcher. Completed earlier components keep their existing backups;
  the wizard does not promise rollback of an entire multi-component installation.
- Skills/config replacement checks include dangling links, using `-e || -L` in Bash and
  `Test-InstallLibExistsOrLink` in PowerShell. Declining replacement skips that component.
- Windows backup tests compare link targets allowing the equivalent `\\?\` namespace prefix,
  while still requiring the backup to be a symlink pointing to the expected target.

**Verification**: `tests/test_install_wizard.py` executes actual wizard functions with isolated
component fixtures. Windows CI runs it alongside `test_install_*_ps.py`.

## Convention: Canonical agents template directory

`agents/` is the sole package source for `AGENTS.global.md`, `AGENTS.project.md`, and `AGENTS-egm.md`.
The identical old root templates are removed. Do not confuse them with the repository's active
root `AGENTS.md`, which remains project-owned.

Both `install-agents` implementations read `agents/AGENTS.global.md`; both Cursor merge implementations
generate rule bodies from that same file. Configuration consumers and documentation use these paths.
The project and EGM templates remain reference supplements for deliberate merging outside Trellis
managed blocks, and are never implicitly applied by a global install. Do not fall back to root copies.

## Convention: Missing CLI bootstrap

Full-profile installs run `deps --apply` after the existing confirmation, before profile writes.
The dual wrappers delegate to `scripts/lib/install_dependencies.py`; `deps` defaults to preview.
Preview performs no package-manager call, installation, path-report write, or environment creation.

- Detect and verify existing GitNexus/Trellis/Graphify commands before installing anything. Keep
  usable versions and fail explicitly on broken commands; do not silently upgrade or repair them.
- Missing npm tools use the official `gitnexus@latest` and `@mindfoldhq/trellis@latest` packages with
  `npm install --global --engine-strict`. Node/npm are prerequisites; no sudo or automatic OS/runtime
  installation. npm's current engine constraints remain authoritative.
- Missing Graphify uses Python 3.10+ with `venv`/pip and the official `graphifyy` package inside
  `~/.agents/tools/graphify`. Reject an arbitrary existing managed directory; preserve partial
  environments for retry. Never install into or modify system Python with global pip.
- A temporary, newline-delimited path report lets the wizard pass npm/Graphify executable paths
  to later component subprocesses. Only the current process PATH changes. Standalone dependency
  execution prints directories for optional persistent PATH setup; shell profiles stay user-owned.
- Append discovered directories after existing PATH entries so Graphify's private Python cannot
  replace the interpreter used by the user's configuration and subsequent components.
- Graphify's separate skill installer also checks the managed environment when PATH lacks its CLI.
- Propagate dependency command failures; do not report success until each CLI probe passes. Global
  dependency installs are retained on failure, and no project init/setup/index command runs here.

**Verification**: Simulate subprocesses in `tests/test_install_dependencies.py`; execute actual
wizard functions and dual entry previews in `tests/test_install_wizard.py` / `test_install_entry_ps.py`.
Tests never download dependencies. Review source/bootstrap calls separately from real network install
acceptance, which remains unrun unless expressly executed.

## Convention: Physical path and Graphify rollback protection

PowerShell backup reservations use a `FileMode.CreateNew` lock file, not `New-Item` directory
creation: a raced directory creator can return an already-created directory to two contenders.
Copy into a unique staging payload, publish only after the copy completes, and remove the lock
and any uncommitted payload in `finally`. Keep timestamp/sequence backup naming and never overwrite
another process's backup. A controlled concurrent regression checks two distinct source contents
produce two distinct backups. Bash retains its atomic `mkdir` reservation.

PowerShell resolves each existing path component with `LinkType`/`Target` metadata before comparing
source/target overlap or backup containment. This includes parent symlinks, relative link targets,
and Windows junctions; missing suffixes are appended after the physical ancestor is resolved.
Follow links with a bounded depth. Cycles, inaccessible metadata, and unsupported extended device
namespaces are refused before mutation, rather than being treated as disjoint paths. DOS and UNC
extended prefixes are normalized consistently. Bash's native Unix normalizer already uses `pwd -P`;
the PowerShell-only path fix aligns with that contract without changing Bash path handling.

For Graphify, record whether the Skill target existed before install. On CLI failure or missing
`SKILL.md`, restore a pre-existing backup or clear a newly created target, including dangling links.
Use the shared rollback helper in both ports so an unsuccessful fresh install can be retried without
`--replace`. Replacement failure must preserve the original Skill body.

**Regression evidence**: `tests/test_install_review_ps.py` verifies source aliases/junctions,
relative targets, nonexistent suffixes, backup containment, cycles/device paths, positive copies
through unrelated aliases, and both Graphify failure modes with retry/original restoration.

## Scenario: Per-server URL conflict prompts

### 1. Scope / Trigger

- Trigger: the no-argument TTY wizard merges managed MCP entries into a host configuration.
- Safety goal: an existing URL is user-owned and must not be replaced by a package default or newly entered Mem0 URL without per-server confirmation.

### 2. Signatures

```text
install.sh / install.ps1           # TTY wizard
  -> install-<host>-merge.sh|.ps1 --interactive
  -> merge_host_mcp.py --interactive --host <codex|cursor|claude|minimax|workbuddy|antigravity> ...

merge_host_mcp.py --interactive
  # Internal flag. Bash and PowerShell entrypoints pass it only when stdin is a TTY.
```

### 3. Contracts

- Show each existing managed URL and default to keeping it.
- Replace an existing URL after explicit confirmation. Show the proposed URL from
  `--recallium-url` / `--mem0-url` or any concrete fragment URL. Because packaged
  templates use explicit placeholders (`__RECALLIUM_URL__`, `__MEM0_URL__`),
  prompt for a new URL when the user confirms replacement without a CLI override.
- Fresh installations skip unconfigured placeholder remote servers in non-interactive
  mode, and offer per-server `Add <Host> <server> URL now?` prompts in a TTY.
- Resolve each selected host profile independently.
- Existing command/args entries continue to use the host's ordinary `--mcp-keep` / `--mcp-overwrite` policy.
- Component and non-TTY calls never read stdin unless their shell entrypoint has confirmed an interactive TTY.

### 4. Validation & Error Matrix

| Condition | Result |
|-----------|--------|
| Existing URL + default/No | Print `KEEP`; preserve the complete existing entry |
| Existing packaged URL + Yes | Replace with the packaged URL after transport validation |
| Existing Mem0 URL + Yes | Validate the proposed or entered URL before replacement |
| Missing packaged Mem0 | Add the host template default or explicit endpoint, when supplied |
| Non-TTY component invocation | Do not prompt; use existing policy flags |
| Remote plaintext HTTP replacement | Print `ERROR:` and leave the target unmodified |

### 5. Good / Base / Bad Cases

- **Good**: keep an existing Recallium URL and replace only Mem0 in the same run.
- **Base**: press Enter for every existing URL; all existing URL entries remain unchanged.
- **Bad**: pass a single global overwrite answer through to every URL-bearing MCP without showing the current value.

### 6. Tests Required

- Codex TOML: independent keep/replace decisions; assert old Recallium remains and Mem0 changes.
- Cursor JSON / Claude JSON: inverse or independent decisions; assert packaged Recallium replaces old value and Mem0 remains when kept.
- Missing Mem0: assert the default is added without an extra URL prompt; test
  explicit overrides and both template defaults across all supported hosts.
- Claude: assert non-`mcpServers` keys in `~/.claude.json` are preserved.
- Regression suite: component CLI, non-TTY no-args, URL transport validation, backup, and rollback behavior remain green.
- TTY smoke test: verify the shell entrypoint propagates interactivity and the resulting host config matches the selected decisions.
- PowerShell: `install-*-merge.ps1` must forward `--interactive` to `merge_host_mcp.py` under TTY (wiring asserted in `tests/test_install_merge_ps.py`).

### 7. Wrong vs Correct

#### Wrong

```text
Overwrite existing MCP entries that conflict? Yes
-> silently replace recallium, mem0, and every other URL entry
```

#### Correct

```text
Existing Codex recallium URL: https://old.example/recallium
Replace ... with https://packaged.example/mcp? [y/N]: n
KEEP: mcp_servers.recallium

Existing Codex mem0 URL: https://old.example/mem0
Replace ... with https://mem0.example.com/mcp? [y/N]: y
OVERWRITE: mcp_servers.mem0
```

## Convention: Managed block global rules, on-demand MCP backup, and Python discovery

- `install-agents.sh` / `install-agents.ps1` delegate document rendering to `scripts/lib/render_agents_doc.py`. For `AGENTS.md`, `CLAUDE.md`, and `CODEBUDDY.md`, package instructions are wrapped in `<!-- AI-WORKFLOW:START -->` / `<!-- AI-WORKFLOW:END -->`. Refreshes replace only the managed block, preserve custom text outside the block, upgrade unmodified legacy template files without duplication, fail closed on malformed/duplicate markers before backup or mutation, and return `UNCHANGED` without creating redundant `.bak` files when bytes match. Antigravity `--antigravity-rule` continues writing standalone `rules/ai-workflow-global.md`.
- `install-claude-merge.{sh,ps1}` are thin wrappers over `install-json-mcp.{sh,ps1} claude`, sharing JSON validation, `--recallium-url` / `--mem0-url` forwarding, and default `~/.claude/.ai-workflow-backups` backup root contracts.
- MCP backup creation in `scripts/lib/merge_host_mcp.py` (`--backup-dir`, `--backup-name`, `--backup-path-file`) is on-demand and atomic (exclusive `O_CREAT | O_EXCL` lock + private staging directory + `os.replace`): `UNCHANGED` runs create no backup directory or `.bak` file; mutating runs back up before write and report the exact path so Codex/Cursor outer scripts still roll back MCP on downstream hook failure.
- `install_lib_python` (`scripts/install-lib.sh`) and `Resolve-InstallLibPython` (`scripts/install-lib.ps1`) unify interpreter discovery: honor `AI_WORKFLOW_PYTHON`, preserve Bash `python3` test function shims, prefer PATH Python, and fall back to repository `.venv` when a required module such as `yaml` is missing from system Python.

## Convention: Timestamped backup names

**What**: Every existing file, directory, or symlink that an installer will overwrite, delete, or migrate is copied first to `<backup-dir>/<name>.<UTC timestamp>.bak`. A same-second collision appends a numeric suffix before `.bak`; an existing backup is never overwritten. Default roots use `.ai-workflow-backups` under the paired host home; legacy backup directories are preserved but receive no new backups.

**Integrity contract**: The helper reserves each backup name with an exclusively created lock file, copies into a private staging payload, and publishes with a same-filesystem rename. Bash uses scoped `noclobber` creation plus a private `mktemp -d` staging directory; PowerShell already uses `FileMode.CreateNew` and a unique staging path. Parallel invocations cannot select the same backup path, and a partial copy is never exposed as a completed `.bak`.

Do not infer exclusive ownership from a `mkdir` exit code: uutils coreutils 0.10.0 can return success after a concurrent creator wins between its existence check and creation call. Keep an eight-writer regression and a deterministic simulation of that utility behavior, asserting distinct backups, exact contents, and no leftover locks or staging directories. Both installer peers retain the same public backup/rollback contract; the PowerShell primitive needs no change.

**Failure contract**: Backup or lock-reservation failure aborts the component before the original target is mutated. Rollback restores from the exact backup path returned by the shared helper without consuming the `.bak` artifact. A host merge that updates MCP and then fails during project-scoped work must restore the original MCP target (including a dangling symlink) or remove a newly created target.

**Transaction boundary**: Each component is transactional within its own write scope, but a multi-component install is not a global transaction. A later component failure does not undo earlier successful components. Multiple installers must not run concurrently; backup-name publication is concurrency-safe, but target mutation is intentionally not serialized. Historical backups are retained until the user removes them.

**Host scope**:

- Codex user installation backs up hooks, merges managed handlers and updates recognized package scripts; foreign handlers, group metadata, events and files are preserved.
- Cursor project replacement backs up rules and hooks, then merges exact package handlers and recognized scripts. It preserves unrelated events, handlers and files instead of deleting the hooks directory.
- Claude merge backs up and updates only the MCP target file (default `~/.claude.json`); non-`mcpServers` keys are preserved; default backup-dir is `~/.claude/.ai-workflow-backups`.
- Installer targets must not overlap packaged source directories, and Cursor/Claude MCP targets must not be the packaged MCP fragment.
- A backup directory must not be the target itself or a descendant of the target being backed up.

**Tests required**: Assert the filename pattern, preserved backup contents, sequential and parallel collision uniqueness, backup-failure behavior, dangling-symlink handling, MCP rollback after project failure, source/target separation, nested-backup rejection, and unrelated host-directory sentinels.

**Windows note**: Dangling-symlink backup parity depends on symlink create privilege. When privilege is missing, PS tests skip with an explicit reason rather than asserting a false pass.

---

## Convention: MCP URL transport safety

**What**: URL-bearing MCP entries are validated in `scripts/lib/merge_host_mcp.py`
before the merged host configuration is written. HTTPS is allowed for remote
servers. Plain HTTP is allowed for the exact loopback hosts `localhost`,
`127.0.0.1`, and `::1`, and literal IP addresses in these explicit networks:

| Address family | Allowed private networks |
| --- | --- |
| IPv4 (RFC1918) | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` |
| IPv6 (ULA) | `fc00::/7` |

This is an explicit CIDR allowlist, not Python's broader `is_private` predicate.
Public IPs, non-loopback DNS names (even if they resolve to a private address),
documentation ranges, link-local addresses such as `169.254.0.0/16` and `fe80::/10`,
and shared-address space `100.64.0.0/10` are not HTTP exceptions. No DNS lookup is
performed to decide trust. IPs immediately outside the allowed networks are rejected.

**Why**: HTTPS remains the remote default; the user explicitly approved HTTP for
self-hosted services on trusted private networks. Keeping the policy in the shared
merge helper prevents Codex TOML and Cursor/Claude/MiniMax/WorkBuddy/Antigravity JSON, including
their PowerShell peers, from drifting.

**Failure contract**: A rejected plaintext HTTP host or unsupported URL scheme prints a
stable `ERROR:` diagnostic and returns non-zero before target mutation. The
calling shell installer retains its existing timestamped backup and rollback
contract. Entries preserved by an explicit `keep` policy are not rewritten.

**Tests required**: Cover Codex and Cursor rejection without target mutation,
the three loopback hosts, all four allowed private networks, both sides of CIDR
boundaries, public/non-loopback DNS and special-use HTTP rejection, the packaged
Recallium HTTPS default, and valid remote HTTPS input. Confirm accepted private
URLs are persisted in both TOML and JSON host formats. PowerShell peers use the
same shared validator and assert reject-before-mutate behavior in
`tests/test_install_merge_ps.py`.

---

## Convention: Shared configuration and native task checks

**What**: `config/effective_config.py` owns defaults/project merge and schema
validation. The config installer copies this runtime file with `defaults.yaml`.
Trellis projects use their local `task.py` for task state and context validation,
then run project-specific checks and record their actual results in the task.

**CI contract**: Ubuntu, macOS, and Windows (`windows-latest`) run `scripts/validate-all-skills.py` and
`python -m unittest discover -s tests -v` directly; POSIX-only Bash test classes skip on Windows while
PowerShell and cross-platform suites execute natively.

**Tests required**: Validate configuration consumer coverage, config component
installation without the removed helper, native task context validation, and
the direct CI command references.

### CI dependency cache contract

- **Scope / trigger**: Changes to Python dependency setup in `.github/workflows/ci.yml`.
- **Signatures**: `actions/setup-python` uses `cache: pip` and
  `cache-dependency-path: requirements-dev.txt`; installation runs
  `python -m pip install -r requirements-dev.txt`.
- **Contract**: Checkout precedes setup. Cache hashing and installation use the same
  committed dependency file on both Ubuntu and macOS; quality runs without `--task`.
- **Validation / errors**: A cache miss is valid. A missing dependency file fails setup;
  failed installation or quality checks must fail the job.
- **Cases**: A cold cache installs dependencies; a warm cache still runs installation
  and quality; a nonexistent dependency path must not be treated as successful setup.
- **Verification**: For the changed commit, inspect both matrix jobs and confirm setup,
  dependency installation, and the shared quality entry all execute successfully.
  CI uses `--format json` so captured test output and failures remain visible in logs.
- **Wrong / correct**: Omitting the path relies on default `requirements.txt` or
  `pyproject.toml` discovery. Explicitly select this repository's `requirements-dev.txt`.

---

## Convention: Skill renames and optional resources

**Manifest contract**: `manifest.yaml` lists only currently distributed Skill names. A renamed or removed
workflow Skill is not silently deleted during an ordinary install. Add it to the installer's legacy list;
`--prune-legacy` must preview the removal and, on execution, create a unique timestamped `.bak` before
removing the old directory or symlink. The current 21-skill manifest includes the restored
`grill-with-docs`, `grilling`, and `domain-modeling`, the AIHero main flow/support capabilities, `retro`,
`setup-matt-pocock-skills`, and `humanizer`.
Restored names must not remain in either shell's legacy list: `--replace --prune-legacy` backs up and
replaces them normally, never removes the newly installed directories. Remaining legacy names are
`openspec`, `review`, `release`, and `karpathy-guidelines-zh`. Graphify remains a separately installed
analysis skill. General constraints remain in AGENTS; Git/release operations retain native authorization.

**Source contract**: New AIHero adaptations carry pinned source URLs/commit and MIT `LICENSE` inside
each skill folder, so copying the folder preserves attribution. Package provenance records original
paths and hashes in `skills/aihero-provenance.json`. Installers do not fetch mutable upstream sources.

**Expanded install checks**: Both peers must copy all current skills and resources, preview without
mutation, and preserve restored names through a replace/prune upgrade while backing up old content.
Full profiles use this same manifest; one-click plans show AIHero/Trellis capabilities and the global
template source. Native project workflows are not copied into unrelated repositories.

**Structure contract**: Every Skill requires `SKILL.md` and `agents/openai.yaml`. `references/`,
`templates/`, `examples/`, `scripts/`, and `assets/` are optional and should exist only when the Skill uses
them. The validator checks relative links and placeholder examples when those resources exist; it must not
require empty directories or placeholder files.

**Tests required**: Assert manifest installation includes every current Skill, legacy rename pruning is
explicit and backed up, a minimal Skill without optional resource directories validates, and existing
optional resources still receive link/placeholder checks.


## Convention: Discovery identity and native-host preservation

### Runtime isolation and Python text boundaries

- **Scope**: Bash consumes native Python text; preservation fixtures also launch PowerShell on Unix.
- **Signature**: `install_lib_python_text <Python args...>` emits LF-delimited text, preserving
  Python's nonzero exit status and stderr before any normalization.
- **Contract**: Catalog names/default mode and resolved lock paths/adoption names use this boundary.
  Remove only a trailing CR from each line, preserving spaces and embedded characters in paths.
- **Errors**: A failed catalog must abort before writes. Do not hide failure behind a successful
  normalization pipeline. Failed lock checks keep their existing fail-before-mutation behavior.
- **Cases**: LF and CRLF output are equivalent; default mode preview and lock adoption both work.
  Unix `pwsh -NoProfile -Command 'exit 0'` can itself create `.cache` and `.local` under HOME.
- **Regression gates**: `test_aihero_install.py` exercises CRLF preview/copy, lock backup/adoption,
  and failed-helper exit codes. `test_host_preservation.py` overrides XDG cache/data/config/state
  roots to fixture-owned runtime directories outside HOME, including inherited values, and checks
  both runtime-only startup and installer previews with the unchanged exact empty-HOME assertion.
  On Windows, native USERPROFILE/AppData roots are separate from installer HOME (which installer
  peers explicitly prefer). Use absolute `shutil.which` shell paths so Windows CreateProcess
  cannot choose its System32 WSL launcher before the intended PATH-resolved Git Bash.
  Bash compares standard host roots after `cygpath -u` format conversion when available:
  native Windows argv/overrides and Git Bash HOME can name the same path differently.
  Keep original I/O paths and caller-visible symlink identity; do not use physical
  resolution to reclassify a custom target as a standard host root.
- **Wrong / correct**: Do not filter runtime directories out of preservation assertions or strip
  all CR bytes from arbitrary output. Isolate runtime state before process startup and normalize
  only the known text boundaries. PowerShell's native text pipeline needs no equivalent change;
  installer ownership, preview and rollback contracts remain the same for both implementations.

The shared `scripts/lib/skill_catalog.py` parser is authoritative for installer
catalog names/mode and package validation. Reject empty/duplicate/illegal names,
source directory/name mismatches and source escapes before writes. Explicit-only
packaged Skills carry both cross-host frontmatter and Codex invocation policy.
Skill metadata absence/format errors in independent installed capabilities are
reported without deleting them or adopting their lifecycle instructions.

Preflight detects managed identities by frontmatter rather than directory name,
including aliases and nested archives; it is read-only and prevents mutation on
an unresolved alias. Invalid metadata on a containing directory does not stop
recursive discovery of nested Skills. Every existing canonical target selected
for replacement or other-root pruning must declare the matching identity in valid
frontmatter; missing, malformed or different identities fail before any writes.
Other-root pruning includes only managed names unless the
independent legacy-pruning flag is also explicitly supplied. Read-only audit uses
native discovery sets: Cursor cross-reads agents/cursor/claude/codex, MiniMax reads
its dataDir plus compatible roots, Codex uses agents plus legacy codex; Claude
and WorkBuddy retain their own native roots. Different payloads for one name are
conflicts. Identical required cross-host copies are reported as equivalent;
within-root aliases and multiple Codex definitions remain conflicts. Full wizard
completion requires the selected-host conflict audit to pass. Installed payload
drift and missing capabilities are available as additional explicit audit gates.

A shared Python hook merger supplies Bash/PowerShell parity. Codex replaces
individual handlers carrying the package marker, preserving mixed-group foreign
handlers and metadata. Cursor updates exact package event/command identities and
rejects customized variants before overwrite. Public context-script paths stay
compatible. Fingerprinted ownership records permit later package upgrades;
unknown/customized scripts fail closed and outer component rollback preserves
MCP/hooks/rules. Preview writes no directories. Agents installation changes only
its document and reports effective nonempty AGENTS.override.md; it does not force
native hook enablement or rewrite model/permission/MCP settings. Codex /hooks
trust and actual application invocation require separate evidence.

MCP input/output is parsed and checked before atomic publication. Codex keep
preserves bytes for valid TOML spellings; targeted updates preserve unrelated
semantic values and source text. Unsupported closed-inline parent rewrites fail
before writes. Python 3.10 needs tomli; Python 3.11+ uses tomllib. WorkBuddy accepts
JSONC comments/trailing commas and BOM; keep remains byte-exact, updates emit
standard JSON with unrelated data retained. Credential-bearing config snapshots
stay in restricted private storage; public evidence contains hashes and redacted
logs.

Regression gates include invalid catalogs, same-name aliases/cycles/cross-root
variants, independent-capability preservation, native TOML/JSONC forms, mixed hook
groups and unknown scripts, inherited environment isolation, no-write previews,
and actual context helper execution. Windows CI runs new-host, preservation,
catalog and MCP-format suites in addition to the existing PowerShell suites.

## Convention: Package Skill ownership and external update locks

`install.sh skills --adopt-skill-lock` and its PowerShell peer explicitly detach manifest names from the
third-party update lock. Standard `~/.agents/skills`, active CODEX_HOME/skills and
`~/.cursor/skills` targets share `~/.agents/.skill-lock.json`; when XDG_STATE_HOME is
configured, use `XDG_STATE_HOME/skills/.skill-lock.json` instead. Custom targets keep
their adjacent `<parent of target skills directory>/.skill-lock.json` behavior. The
shared path resolver is used by both the component and full-profile wizard.
Custom target spellings such as `.` and `skills/.` refer to the target directory's
parent, while an existing symlink target retains the caller-visible parent.

Replacement and adoption are separate choices; normal installs preserve external locks.
The recommended Codex/Cursor wizard offers a separate default-no ownership prompt when
the selected lock exists and Skills are being installed. Declining or skipping Skills
preserves registration. Adoption changes shared metadata, not other hosts' Skill trees.
Preview validates and reports the selected entries without creating files. Missing locks
or no matching entries are no-ops.

Validate that the lock is a regular, non-symlink JSON file containing a `skills` mapping
before replacing any Skill. Preserve unrelated names and all other JSON metadata. Back up
the original lock using the shared timestamped helper, then replace its selected entries
atomically only after all Skill copies succeed. Adoption failure rolls back both the Skill
tree and exact lock contents. An explicit later upstream reinstall can still replace the
adapted Skills; users must select non-conflicting upstream names instead.

Tests must cover exact-name adoption, unrelated metadata, preview, opt-in behavior,
malformed/symlink rejection, no matching entries and restoration after lock-write failure.
Also cover standard host/XDG resolution, custom-target fallback and real TTY consent,
decline and skip paths for the recommended profiles.


## Merge integration: optional onboarding and lock identity

The 20-capability catalog retains the existing 19 portable Skills and adds the
explicit-only `setup-matt-pocock-skills` compatibility tool. Adapted Skills do not
require onboarding again. Create third-party bridge documents only for consumers
that actually need them; native Task/PRD/spec paths remain authoritative. Setup's
source history is disclosed separately in THIRD_PARTY_NOTICES.md; do not invent a
pinned upstream commit for this locally rewritten compatibility entrypoint.

Lock selection and JSON updates share `scripts/lib/adopt_skill_lock.py` across
Bash and PowerShell. Compare logical/caller-visible paths, including dot targets
within symlink directories, and verify any supplied logical cwd against the real
cwd before using it. A custom alias must not accidentally adopt the shared global
lock. Reject duplicate JSON keys and preserve unrelated registration/preferences.
Use a path-based permission operation supported by Windows Python 3.10-3.12.
Backup, malformed input, opt-out/preview and apply-failure rollback must have
fixture evidence through both actual installer entrypoints.

CI retains direct Skill validation/unittest jobs and all Windows suites. Both
Python cache steps reference requirements-dev.txt; verbose unittest output
provides failure diagnostics without reviving removed workflow_check.py.
