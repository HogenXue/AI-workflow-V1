# Audit the AI harness and add Antigravity support

## Goal
Review the current AI-workflow harness at main commit 36f4a4e and add Google Antigravity as a supported installer host while preserving Trellis ownership and existing host behavior.

## Requirements
- Audit workflow ownership, Skill routing/configuration, installer discovery, MCP defaults, backups, preservation and verification. Report confirmed findings with reproduction evidence and source locations.
- Add Antigravity to the Bash and PowerShell installer entrypoints, interactive selection, native MCP merge and Skill discovery audit.
- Use the Google-documented customization root `~/.gemini/config` for App, CLI and IDE. Install manifest Skills under `skills/`, paired package configuration under `config/`, an always-on package rule under `rules/` and MCP servers in `mcp_config.json`.
- Reuse existing profile and component primitives. Write remote endpoints as `serverUrl` and accept the native `url` alias when reading existing entries. Preserve unrelated data and existing values under keep and interactive-confirmation policies. Add Mem0 when an explicit endpoint is supplied or entered at the interactive prompt.
- Keep existing backup, preview, failure-stop and home-isolation contracts. Test package-sourced global instructions, explicit Mem0 URL behavior, native URL aliases, transport switching, malformed input, duplicate Skill discovery and cross-host isolation.
- Keep the unrelated 11-20 installation task intact. Work in the selected workspace.
- The user's follow-up authorizes the GitNexus refresh, repository adaptation and isolated tests.

## Acceptance Criteria
- [x] A source-backed review and baseline test results are recorded.
- [x] Antigravity native paths and formats are verified against current primary documentation.
- [x] Current formal impact evidence covers the shared installer changes.
- [x] Both installer ports accept the new host and the full profile installs into the documented paths.
- [x] MCP merge preserves unrelated values and uses Antigravity-native remote server properties.
- [x] Skill audit includes the new host and its documented alias locations.
- [x] Focused regression and preservation tests pass, with unavailable platform checks disclosed.
- [x] Native final Spec/Standards review and installer documentation are complete.

## Local installation

The user authorized installing the profile into the existing local Antigravity customization root and verifying it in the native runtime. Use the verified Codex Mem0 endpoint for the new Antigravity entry and preserve existing personal customizations and other hosts.

- [x] Install and verify the 21 packaged Skills, paired configuration, global rule and three MCP entries.
- [x] Verify Skill discovery and global rule loading in a native Antigravity client.
- [x] Verify the MCP endpoints and their connection status in the native client.
