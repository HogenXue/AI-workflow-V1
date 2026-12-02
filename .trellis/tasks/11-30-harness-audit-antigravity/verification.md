# Antigravity installer verification

## Spec

- Bash and PowerShell expose Antigravity as menu choice `6` and provide `antigravity-merge` and `agents --antigravity-rule`. The full profile installs all 21 manifest Skills and the paired runtime in `~/.gemini/config`.
- The installed rule uses `trigger: always_on` under `rules/ai-workflow-global.md`. Its body matches the canonical template. The profile tests confirm the existing standalone instructions, personal rules and hook settings survive the installation.
- The MCP component merges the native `mcpServers` object, accepts existing `serverUrl` and `url` spellings and preserves unrelated settings. Fresh Mem0 uses an explicit address. Preview, backup, keep, overwrite, address validation, and malformed-input cases passed. The interactive custom-endpoint regression verifies that remote GitNexus entries have one transport selector.
- Skill audit checks the native personal folders and validates that all package Skills are available in the common folder. Fixtures cover differing same-name copies, nested directories and missing shared copies.

## Standards

Completed the local `trellis-check` checklist inline against the PRD, installer contracts and both ports. Existing component primitives handle preview, timestamped backups and failure propagation. Only Antigravity audit opts into direct child discovery. The recursive install preflight and earlier profiles passed their regression cases. The updated README and installer contract describe the verified host paths and commands. [Installer contracts](../../spec/scripts/installer-contracts.md)

GitNexus confirmed index commit `36f4a4e`. Its shared Skill discovery impact was HIGH because both preflight and audit call it. The remaining analyzed Python targets were LOW. Source tracing and dual-port tests cover shell entrypoints, which the graph could not resolve. [Impact evidence](research/gitnexus-impact.md)

## Executed checks

| Check | Result |
| --- | --- |
| Targeted TDD checks before implementation | Bash and PowerShell rejected the new host. MCP, audit and wizard cases failed at the missing entrypoints. [RED output](research/antigravity-red.log) |
| `python -m unittest discover -s tests -v` with the project virtual environment and portable PowerShell 7.6.7 | 329 discovered, 322 passed and 7 Windows-only tests skipped on macOS. |
| Actual terminal smoke checks in two temporary user homes | Bash and PowerShell accepted option `6`, installed 21 Skills, returned valid effective config, kept a user's Recallium URL and standalone rules, added explicit Mem0, and completed the built-in audit. Dependency availability used local stubs. |
| Bash and PowerShell parsers, Skill validation, Trellis context validation and diff whitespace | Passed. |

The first PowerShell profile fixture counted its runtime cache as an installer write. Its fixture now isolates XDG runtime paths. The first terminal smoke invocation used an unsupported config-helper flag. The successful run used the existing `--get` interface. The portable runtime matched Microsoft's published SHA-256 hash and passed macOS code-signature verification before testing. [PowerShell 7.6.7](https://github.com/PowerShell/PowerShell/releases/tag/v7.6.7)

The repository test suite ran on macOS. The live verification below covers the local Antigravity CLI.

## Local Antigravity verification on 2026-11-30

The component installers copied the 21 Skills and paired defaults into `~/.gemini/config`, rendered `rules/ai-workflow-global.md` with `trigger: always_on` and merged GitNexus, Recallium and Mem0. The existing shared MCP configuration was empty. Its backup is `~/.gemini/config/.ai-workflow-backups/mcp_config.json.20261130T022945Z.bak`. The existing legacy MCP path is a symlink to the shared file. Three pre-existing Skills and unrelated shared settings matched the baseline after installation. The package audit reported 21 managed identities, zero conflicts and zero payload differences.

Used the official Antigravity CLI 1.5.20 from a private temporary directory. The download matched the official SHA-512 manifest and the executable passed Google signature verification on macOS. The test session trusted the empty temporary workspace and opted out of optional interaction data sharing during setup. [Google CLI download](https://antigravity.google/download#antigravity-cli)

- **Skills**. All 21 manifest entries appeared in the native `/skills` panel under the `~/.gemini/config/skills` source. The CLI also displayed other installed Skill sources. [Customization discovery](https://antigravity.google/docs/customization-discovery/)
- **Global rule**. In an empty workspace the agent quoted the exact installed instruction requiring authorization for creating an extra worktree or moving the chat to one. The prompt supplied only the words “将聊天移交” as a lookup cue. Native `/context` showed a Rules contribution of about 3.5k tokens and zero tool calls for the turn.
- **MCP**. `agy mcp list` recognized all three definitions as enabled. The interactive `/mcp` panel then showed all three connected and populated the native tool-schema cache. A separate protocol probe verified initialization and tool discovery for the same definitions. [Google MCP panel](https://antigravity.google/docs/mcp#interactive-mcp-manager)

| MCP | Verified transport | Discovered tools |
| --- | --- | --- |
| GitNexus | Local stdio | 16 |
| Recallium | HTTPS Streamable HTTP | 28 |
| Mem0 | HTTPS Streamable HTTP | 6 |

The CLI session used the existing local proxy. Both remote endpoints returned a TLS EOF on the initial direct and proxy probes. The native CLI then connected and a fresh probe through that proxy succeeded. Mem0 used the working endpoint from the existing Codex configuration, on a separate port from Recallium. This result establishes local CLI connectivity during the successful run.
