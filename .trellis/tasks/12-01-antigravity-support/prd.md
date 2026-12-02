# Add native Antigravity workflow profile and validate in Antigravity before publication

## Goal

Add sixth host profile, native Skills/rules/MCP discovery and safe installers on Bash/PowerShell; test in installed Antigravity before scoped commit/push.

## Requirements

- Add Antigravity as the sixth supported host in Bash/PowerShell full and component installs.
- Install all manifest Skills and paired defaults to `~/.gemini/config/{skills,config}`.
- Generate one native always-on modular rule from `agents/AGENTS.global.md` at
  `~/.gemini/config/rules/ai-workflow.md`; preserve other global/workspace rules.
- Merge native `mcpServers` at `~/.gemini/config/mcp_config.json`, using `serverUrl`
  for HTTPS Mem0 (8103) and Recallium (8102), plus stdio GitNexus. Keep existing
  endpoints/options by default, support explicit overrides and back up before writes.
- Extend host discovery/audit to canonical and documented legacy Skill roots; fail on
  conflicting managed identities without deleting independent Skills or plugins.
- Trellis remains the sole Task/spec/lifecycle owner. Do not install guessed hooks,
  initialize projects, change trust/models/permissions, or add another workflow tracker.
- User goal authorizes real Antigravity installation/acceptance and scoped commit/push
  only after that acceptance passes. Existing CRLF repair/unrelated dirty work remains out
  of publication; include the service-port correction on which the new profile depends.

## Acceptance Criteria

- [x] Native format, paths, preview, backups, keep/overwrite, URL aliases and preservation pass.
- [x] Wizard choice 6, multiselect/failure-stop, all 21 Skills/config and audit work on both ports.
- [x] Existing hosts retain their behavior; targeted compatibility checks pass.
- [x] Installed Antigravity 2.35.2 confirms Skills/rules/MCP load and a bounded read-only test.
- [x] Spec/Standards and exact staged-scope checks pass before normal push.

Delivery is performed after acceptance: commit the exact allowlist, push normally, then
verify the remote SHA and record the outcome in the final delivery receipt and memory.

## Notes

- Keep `prd.md` focused on requirements, constraints, and acceptance criteria.
- Lightweight tasks can remain PRD-only.
- For complex tasks, add `design.md` for technical design and `implement.md` for execution planning before `task.py start`.
