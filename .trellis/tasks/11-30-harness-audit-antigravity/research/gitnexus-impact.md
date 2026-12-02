# Installer impact before implementation

`gitnexus analyze --skip-agents-md` indexed commit `36f4a4e` with 1,965 nodes, 3,480 relationships and 58 flows. Both CLI status and the MCP repository listing confirmed the current commit. The analyzer refreshed six tracked GitNexus Skill files as a side effect. Their pre-run contents were restored after checking the diff.

| Target | Risk | Direct callers reported by GitNexus |
| --- | --- | --- |
| `merge_json_mcp_servers` | LOW | `merge_cursor_json`, MCP `main` |
| `merged_server_entry` | LOW | `merge_codex_toml`, `merge_json_mcp_servers` |
| `host_roots` | LOW | `audit` |
| `audit` | LOW | Skill catalog `main` |
| `discover` | HIGH | `preflight`, `audit` |

Analysis used `gitnexus impact --repo AI-workflow-V1 --direction upstream --depth 2`. The index could not resolve Bash and PowerShell entrypoints. Current source traces the installer dispatch through the existing full-profile components, the shared JSON driver and the Skill audit. The affected regression scope includes the previous five host profiles, both wizard ports and their shared Python helpers.

GitNexus MCP rated `discover` HIGH before edits because both installation preflight and user-facing audit call it. The default traversal stays recursive. Only the Antigravity audit selects single-layer scanning. Regression scope includes existing nested aliases and symlink cases.
