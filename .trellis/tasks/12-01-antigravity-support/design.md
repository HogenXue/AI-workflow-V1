# Native Antigravity profile

Use current official shared configuration locations. Skills are standard packages in
`~/.gemini/config/skills`; paired package defaults stay at the relative `../config` root,
which is `~/.gemini/config/config`. A generated `rules/ai-workflow.md` with
`trigger: always_on` avoids replacing a user's accumulated GEMINI.md/AGENTS.md files.
An optional agents renderer format is shared by both shell ports; plain installs stay identical.

Add `antigravity-merge` through the shared JSON MCP driver. Antigravity uses canonical
`serverUrl`; accept its documented `url` alias when reading existing endpoints and preserve
all entry options under keep policy. No HTTP/SSE guessing, native settings rewrite or hooks.
Installer-only home override is explicit and isolated; it does not imply the app watches a
custom directory. Wizard choice 6 uses the canonical home unless explicitly configured.

Keep legacy Skills as audit inputs, never automatic migration/deletion targets. Register
same-name conflicts so an older global copy cannot silently shadow the installed package.
The runtime has built-in planning features; the installed rule directs work through existing
Trellis artifacts and explicit user authorization, rather than starting a parallel plan system.

GitNexus reports LOW for the JSON merger (main and merge_cursor_json callers); review both
direct call sites and regression-test other JSON hosts. The newer catalog helper is absent
from its index; its local audit callers are traced directly and covered by discovery fixtures.

Sources checked 2026-12-01:
- https://antigravity.google/docs/skills/ — current global/legacy Skill locations.
- https://antigravity.google/docs/rules — modular global rules need native trigger frontmatter.
- https://antigravity.google/docs/mcp — canonical config and remote URL schema.
- https://antigravity.google/docs/customization-discovery — explicit discovery and alias sources.

Local installed application: Antigravity 2.35.2. Its bundled `agentapi` exposes bounded
conversation and metadata commands; use native application evidence rather than treating
payload equality alone as host acceptance. Authentication or UI constraints must be reported,
not bypassed or counted as successful acceptance.
