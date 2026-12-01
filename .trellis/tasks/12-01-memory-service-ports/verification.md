# Port correction verification — 2026-12-01

## Change and cause

All five packaged host definitions previously pointed both services at HTTPS port 8102.
The user confirmed Mem0 is 8103 and Recallium is 8102, then requested a code correction.
Mem0 now uses `https://www.59005046.xyz:8103/mcp` in the Codex TOML and Cursor, Claude,
MiniMax Code and WorkBuddy JSON fragments. Recallium remains at its correct
`https://www.59005046.xyz:8102/mcp` endpoint. Hostname, HTTPS, path and transport fields
are preserved. README and current installation contracts describe the distinct defaults.

The merger and shell wrappers read these fragments; no parser, policy or wrapper behavior
change was needed. Both Bash and PowerShell entrypoints were tested against disposable homes.
Current user-level MCP entries were not reinstalled or edited. A saved endpoint, including an
old Mem0 default, remains unchanged under keep policy; replacement uses the corrected template
only when explicitly selected. Historical task records and deliberate old-address fixtures
were not rewritten.

## Tests

- RED: updating endpoint expectations before templates produced 15 failing host subcases
  across template identity, fresh merge and interactive replacement. The actual failure was
  Mem0 port 8102 instead of 8103; override and keep scenarios already passed.
- GREEN: `python -m unittest discover -s tests -p test_mcp_defaults.py -v` — 6 tests passed,
  each covering all five hosts: template values, fresh defaults, explicit Mem0 override,
  interactive keep, interactive replacement and noninteractive keep of old saved ports.
- `python -m unittest discover -s tests -p test_mcp_native_formats.py -v` — 15 tests passed,
  covering native TOML/JSONC forms, atomic updates and preservation/error behavior.
- `python -m unittest discover -s tests -p test_validate_all_skills.py -k test_readme_describes_packaged_mcp_and_runtime_truthfully -v`
  — 1 test passed, now requiring both documented endpoint URLs.
- Native PowerShell installer entrypoints: all five hosts installed into isolated profiles;
  parsed resulting TOML/JSON maps matched Mem0 8103 and Recallium 8102 exactly.
- Native Bash entrypoints in a temporary Unix snapshot: the same five-host assertions passed;
  the changed interactive missing-Mem0 regression also passed. Only snapshot shell files were
  normalized to LF, and the fixture was cleaned up; no worktree or repository newline changes.
- Native task context validation and Git whitespace checks passed.

No backend request is needed to establish the correctness of template ports. These checks
do not claim availability of remote services or application-side MCP reload.

## Native Spec/Standards review

Spec: all requested host defaults and current docs agree with the confirmed service mapping.
Overrides affect only Mem0 and existing endpoints retain their documented keep semantics.
Standards: native host formats, HTTPS and the shared dual-shell contract are preserved.
All checks use disposable paths; no service operation, global setting, commit/push or archive.
No blocking findings. This is a known configuration-value correction with no code symbol or
cross-module API change, so focused source review/tests were sufficient.

Task-owned existing-file scope: the five MCP template files; `README.md`,
`trellis/README.zh-CN.md`; three endpoint-related sections of
`.trellis/spec/scripts/installer-contracts.md`; and `test_mcp_defaults.py`,
`test_install_interactive.py`, `test_validate_all_skills.py`. Pre-existing CRLF hook repair
changes in the shared spec, hook merger, preservation tests and older installation PRD were
retained and are not part of this correction. Other untracked work is preserved.
