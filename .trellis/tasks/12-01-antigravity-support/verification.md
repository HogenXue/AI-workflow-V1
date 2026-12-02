# Antigravity verification — 2026-12-01

## Implementation and scope

Added wizard choice 6 and `antigravity-merge` to both installer peers. The shared JSON driver
uses the canonical `~/.gemini/config/mcp_config.json`, native `serverUrl`, Mem0 8103 and
Recallium 8102, while recognizing existing `url` aliases and preserving keep/override behavior.
The global source is rendered as one native always-on rule at `rules/ai-workflow.md`; existing
GEMINI/AGENTS files and native configuration are not replaced. All manifest Skills and their
paired defaults install under the shared native home. No hooks, tracker or new worktree.

## Executable checks

- RED: new native profile/rules/discovery tests initially failed on the missing component,
  missing renderer option and unsupported host. No unrelated failure is counted as RED.
- Windows native component/discovery tests: 6 passed initially, with native-Unix cases skipped.
  The subsequently added real full-profile function test passed and verified all 21 Skills,
  defaults, rules, MCP and preservation of independent Skill/settings state.
- Windows wizard harness: 13 passed, including choice 6, duplicate selection, native targets,
  renderer forwarding and failure-stop. The source-contract test was extended for Antigravity
  and its existing locale-dependent read was made explicitly UTF-8; all 3 source checks passed.
- Shared endpoint defaults: 6 tests, each across all six hosts, passed. Explicit overrides,
  saved old addresses, interactive keep and replace retained their semantics.
- Native TOML/JSONC and atomic-update regressions: 15 passed.
- Existing PowerShell merge smoke tests: 13 passed. Existing host preservation: 9 passed,
  including local pre-existing CRLF cases (those source changes are excluded from publication).
- Existing catalog copy/conflict distinction: 1 passed.
- Unix temporary LF snapshot: Antigravity native Bash/discovery/full-profile cases 7 passed
  (PowerShell-only cases skipped), wizard cases 15 passed, and defaults cases 6 passed.
  Only the snapshot shell files were normalized; it was cleaned up.

## Installed Antigravity acceptance

Installed into the real shared Antigravity home using native components: Skills, paired config,
generated rule, MCP merge and the complete/current audit all returned 0. All 21 installed Skill
payloads matched source. Independent native config/settings and standalone global guide files
were hash-checked unchanged. The pre-existing empty MCP file was backed up by the native merger.
Raw snapshots/logs are outside Git with user-only ACLs.

Using the installed Antigravity 2.35.2 application through native Windows automation:

- Customizations > Installed displayed all 21 package Skills as global capabilities across the
  paginated list, including Humanizer, both Grill forms, implementation/review and task slicing.
- The native rule list displayed `ai-workflow.md` from the shared rules directory.
- Started one read-only, **No Project** conversation, leaving business repositories and their
  branches untouched. The UI showed the agent reading SKILL.md, then returned:

  `HUMANIZER_RESULT: The sky is blue.`

  Its workflow answer identified Trellis as the sole owner of task/spec/state when present,
  and retained existing workflows for projects without Trellis.
- The initial MCP panel had cached an empty list. After the new session and reopening Installed,
  it displayed 3 MCP servers: **GitNexus Ready / 13 tools**, **Mem0 Ready / 6 tools**, and
  **Recallium Ready / 28 tools**. This verifies actual native initialization/tool discovery;
  no update, trust bypass, model-setting change or application restart was required.
- No remote business/write tools were exercised. Raw UI trees/screenshots, user identity and
  conversation identifiers are excluded from published evidence.

The private audit harness once resolved a dependency-less Python for an auxiliary catalog read
after successful components. Payload verification was completed separately without reinstalling
or replacing the original snapshot; it is not presented as an installer failure.

## Spec and Standards review

No blocking findings. Official native discovery, modular rules and MCP schema are respected;
Trellis remains the lifecycle owner. The optional renderer leaves plain guide behavior unchanged.
Shared merger call sites were reviewed after GitNexus returned LOW (two direct callers/processes).
The newer catalog helper is not indexed; its local audit callers and root handling were checked
directly. No graph rebuild or false zero-impact claim.

Publication includes the dependency port correction and this Antigravity feature. The earlier
CRLF hook-repair files/hunk and unrelated installation logs/tasks remain outside the allowlist.
Staged-tree validation and remote-SHA verification complete the final delivery gate.

The staged-only export (excluding the pre-existing CRLF patch) passed 7 Antigravity cases
plus 8 baseline host-preservation cases on Windows, and 7 Antigravity cases plus 7 baseline
host-preservation cases on Unix. Each platform explicitly skipped the other platform's six
cases. An initial helper run raced two `write-tree` calls; a single immutable tree snapshot
removed that runner race without deleting a Git lock. Windows Git archive EOL conversion
was normalized only inside the Unix fixture; the staged shell blobs themselves were LF.

Final GitNexus staged scan was LOW. Exact scope is 40 files, including the dependency port
correction records. The old hook merger/preservation test/installation PRD and the old CRLF
spec hunk remain unstaged. The final documentation updates do not change tested code coverage.
