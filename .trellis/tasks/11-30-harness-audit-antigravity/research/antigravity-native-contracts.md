# Google Antigravity native contracts

Verified on 2026-11-30 against current Google documentation.

- Personal App/CLI customizations share ~/.gemini/config. Skills are placed in skills/<name>/SKILL.md. Workspace customizations use .agents and parent discovery stops at the repository root. The IDE additionally reads a legacy ~/.gemini/antigravity/skills path. CLI-only alias paths can shadow the shared personal copy. Source — https://antigravity.google/docs/customization-discovery/
- The App and CLI recognize standalone global instructions in `~/.gemini/config`. The IDE's documented global locations list standalone files in `~/.gemini` and modular rules in `~/.gemini/config/rules/`. An always-on modular rule is common to the three surfaces and keeps the user's existing instruction files active. [Google rules](https://antigravity.google/docs/rules)
- Personal MCP configuration uses ~/.gemini/config/mcp_config.json with an mcpServers object. Local entries select command. Remote Streamable HTTP entries select serverUrl, with url as a supported alias. Legacy SSE/httpUrl are unsupported in the desktop/CLI native file. Preserve headers, enablement and timeouts. Source — https://antigravity.google/docs/mcp
- App and IDE can discover the shared personal Skill path. CLI slash commands can be refreshed using /skills reload. Isolated file installation does not establish live host loading or connection success. Source — https://antigravity.google/docs/skills
