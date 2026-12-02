# Harness review at 36f4a4e

## Scope and evidence
Reviewed the current repository system, including global/project instruction routing, the manifest and Skill consumers, native installer entrypoints, profile pairing, shared MCP merge, Skill discovery, backup/preservation contracts and tests. This is a system review of the explicitly requested current baseline, not an inferred historical diff. Antigravity is an additional requested capability.

## Confirmed findings

### P1 — Fresh Mem0 installation selects the Recallium backend by default
Source locations include trellis/codex/mcp/mem0.toml:2, the four JSON host fragments and scripts/lib/merge_host_mcp.py:321-330. All five host defaults assign the same 8102/mcp URL to Recallium and Mem0. The repository's own 11-05 Claude repair record establishes that the two existing services were independently verified at 8102 and 8103, respectively. A clean-home codex-merge preview with no Mem0 URL printed ADD: mcp_servers.mem0. The installed Mem0 name therefore does not guarantee the expected six-tool backend. Existing checks assert the copied default, so a green suite does not detect this configuration error. Recommended resolution is explicit service-specific Mem0 configuration, using the existing placeholder/skip behavior or a verified service-specific default. Existing user's configured URLs must be retained.

### P2 — Global instruction refresh discards custom rules from the active file
Source location scripts/install-agents.sh:104-121, with the corresponding PowerShell installer and full-profile agents --apply invocation. In a temporary home, an existing instruction requiring approval before worktree creation was replaced. Installer returned zero, and the rule survived only in the timestamped backup. This is documented whole-document replacement behavior, but it makes user additions ineffective after a routine profile refresh. The 11-20 task's manual staging overlay confirms the same update-maintenance gap. A package-owned managed section or a separate additive package rule would make this behavior maintainable. Until then, installation should explicitly identify custom content and preserve it through the installed source overlay. No actual user instruction files were changed by this review.

## Requested capability gap
Neither installer parser, component dispatcher, profile map, MCP host selector nor Skill audit accepts Antigravity. Trellis platform tags alone do not provide host installation. The proposed native path mapping and shared-driver changes are recorded in design.md and the primary-source research.

## Spec dimension
The existing package follows the documented Trellis ownership, manifest distribution, native host mapping, explicit project paths and component backup contracts in the reviewed flows. The requested Antigravity acceptance criteria are not yet implemented. The new-host implementation is waiting for the current formal impact prerequisite.

## Standards dimension
The existing shared JSON driver, profile helper and Skill catalog are appropriate reuse points. A new independent workflow or copied host tree would duplicate state and formats. The current native formats, strict parsing, atomic JSON writes, timestamped backups and isolated fixture tests provide reusable protections. Whole-profile installation is explicitly a sequence of component transactions, so later failure does not restore earlier successful components.

## Executed verification
- Skill validation passed for all 21 manifest entries.
- Baseline unittest discovery passed with 318 tests discovered, 85 skipped and 233 executed successfully in 37.032 seconds. PowerShell is unavailable locally, so native PowerShell tests were skipped. See baseline-tests.log.
- An initial run invoked the project Python by absolute path without adjusting PATH. Spawned shell installers selected system python3, which lacked PyYAML, producing 48 failures. Retrying with the project virtual environment first on PATH passed. This is an environment selection failure, not evidence of 48 independent implementation defects.
- Temporary-home probes reproduced custom-instruction replacement and fresh Mem0 default selection. No real host configuration was modified.
- GitNexus query/impact could not resolve the current symbols from its July index. No valid risk level was returned.
- Graphify CLI invocation failed because its installed interpreter path no longer exists. Read-only traversal of the existing graph found extracted installer/profile relationships. Its built_at_commit is also fe465bb. No graph was rebuilt. Graph traversal used no LLM/API tokens.

## Remaining verification

The baseline review ran repository fixtures and file checks. The follow-up records the completed Antigravity implementation, test results and remaining runtime coverage. [Verification](../verification.md)
