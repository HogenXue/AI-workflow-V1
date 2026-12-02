# Antigravity adaptation

## Current architecture
Trellis owns task state and artifacts. Shared package Skills and AGENTS provide behavior. Bash/PowerShell entrypoints select host profiles and call component installers. skill_catalog.py defines managed identities and discovery. merge_host_mcp.py merges native TOML/JSON. Host-specific fragments hold defaults. Existing installers back up each component and stop on errors.

## Native Antigravity mapping
Use `~/.gemini/config` as the customization root. The MCP component accepts `--antigravity-home` for an alternate root. Skills go into `<root>/skills`. The paired runtime goes into `<root>/config` because Skill helpers resolve `../../config` from their Skill directory. MCP goes into `<root>/mcp_config.json`.

The App and CLI recognize `<root>/AGENTS.md`, while the IDE's documented global paths include `<root>/rules/*.md`. Generate `<root>/rules/ai-workflow-global.md` from the canonical template with `trigger: always_on` using the existing `agents` component. A dedicated rule preserves the user's standalone instructions and other rules.

Keep workspace initialization and native hook integration with the existing project workflow. Native-hook packaging is not required for parity with the existing document-host profiles. Runtime App/CLI discovery and MCP connection checks need an installed Antigravity environment and remain separate from isolated installer tests.

## Changes
1. Extend both installer menus, parsers, component maps and full-profile routing with a sixth Antigravity selection.
2. Add thin install-antigravity-merge.sh/.ps1 wrappers around the shared JSON driver. Extend native default path and explicit override handling in both drivers.
3. Add an Antigravity MCP fragment with command-based GitNexus and serverUrl remote entries. Use explicit Mem0 configuration to avoid copying the existing incorrect default backend address into the new host.
4. Extend the shared JSON merge for serverUrl and the supported url alias. Include serverUrl among removed connection selectors when switching transports. Keep existing hosts' output shape unchanged.
5. Audit the canonical personal Skill folder and the documented IDE and CLI alias roots. Scan their direct Skill children and require the shared folder for completeness across all three surfaces.
6. Extend existing isolated-host and wizard tests in RED/GREEN steps. Document native paths, Bash/PowerShell commands, reload behavior and runtime verification limits.

## Risk and gate
The user authorized the update. GitNexus CLI and MCP now report commit `36f4a4e`. The merge, host-root and audit reports are LOW. The shared Skill scan was rated HIGH because installation preflight also calls it. Antigravity audit opts into a single-layer scan through a keyword argument with the existing recursive behavior as the default. GitNexus does not resolve the Bash or PowerShell installer entrypoints in this index. Source tracing covers their direct dispatch, and both ports have isolated regression tests. See [impact evidence](research/gitnexus-impact.md).

The existing Graphify CLI has a stale interpreter path. Read-only traversal of graphify-out/graph.json confirms an older extracted install_profile_codex -> run_component relationship, but its July graph cannot validate the current JSON driver. Current source inspection is the authoritative review evidence.
