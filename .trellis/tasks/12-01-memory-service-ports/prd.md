# Correct packaged memory service ports

## Requirements

The user confirmed Mem0 uses port 8103 and Recallium uses port 8102, then explicitly
requested correcting the project code as well as saving that fact in memory.

- All five supported host templates must use `https://www.59005046.xyz:8103/mcp`
  for Mem0 and retain `https://www.59005046.xyz:8102/mcp` for Recallium.
- Update current README/spec defaults and corresponding tests, not historical task records.
- Preserve HTTPS, hostnames, paths, native transport fields, explicit Mem0 URL overrides,
  existing-address keep behavior and per-server interactive replacement behavior.
- Work in the selected checkout. Preserve pre-existing CRLF repair and installation records.
  No user-level MCP configuration write, reinstall, service operation, commit/push or archive.

## Acceptance and checks

- [x] Package defaults, fresh merge and interactive replacement use distinct correct ports
  for Codex, Cursor, Claude, MiniMax Code and WorkBuddy.
- [x] Explicit override affects Mem0 only; keep policy preserves existing addresses.
- [x] Current documentation agrees with the packaged endpoints.
- [x] Focused default/format tests and native PowerShell/Unix installer checks pass using
  isolated fixtures; no live backend request is needed to verify template port mapping.
- [x] Native task validation, Spec/Standards review and scoped whitespace checks pass.

This is a lightweight configuration correction; PRD-only planning is sufficient.

Publication follow-up: the user's subsequent goal authorizes scoped publication of this
port correction as a dependency of `12-01-antigravity-support`, after real Antigravity
acceptance. Other exclusions and preservation boundaries still apply.
