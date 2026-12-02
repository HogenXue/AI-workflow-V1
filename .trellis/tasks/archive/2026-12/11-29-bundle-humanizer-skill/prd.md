# Bundle Humanizer in automatic Skill installation

## Goal

Include `blader/humanizer` in the package's automatic Skill installation.

## Requirements

- Bundle the upstream Skill, Codex agent metadata, and MIT license from one pinned revision.
- Register `humanizer` in the shared `manifest.yaml` used by the Bash and PowerShell installers.
- Use the existing local copy flow for full-profile and Skills-only installs.

## Acceptance Criteria

- [x] The package has one discoverable `humanizer` Skill with valid Codex metadata and recorded upstream provenance.
- [x] A Skills-only preview includes `humanizer` and a fresh copy to a temporary target includes its full payload.
- [x] The existing package validation and installer inventory tests reflect the added Skill.

## Verification scope

- Compare the packaged payload with the pinned upstream files.
- Run `scripts/validate-all-skills.py` and the focused package and Skill installer suites using temporary environment paths. Check both installer peers when their runtimes are available.
- Host installation is outside this repository change.

## Verification results

### Spec

- `python3 -B scripts/validate-all-skills.py` accepted all 21 Skills, including `humanizer`.
- `python3 -B -m unittest discover -s tests -p <suite>` ran with temporary home and runtime directories. The package validator suite passed 35 tests, the Bash component suite passed 41, and the shared installer suite passed 6 Bash tests. Its 3 PowerShell cases were skipped because `pwsh` is unavailable.
- The Bash preview listed `humanizer` without creating the target. The fresh-install test compared the copied Skill, metadata, and license byte for byte with the package.

### Standards

- `git hash-object --no-filters` matched all three packaged files to their GitHub blobs at `a32f24407364c74c812b43c15926d638bee1e072`. The MIT license and pinned source are recorded with the package.
- Both full-profile installers route their Skills step through the component that reads the shared catalog. The existing installer contract covers the new manifest entry. No durable spec change was needed.
- Scoped `git diff --check` passed. The implementation is in the working tree.

## Local installation follow-up

The user requested installation on this Mac for WorkBuddy, Codex, T3 Code, Cursor, and DeepSeek Harness.

- Installed Humanizer 4.0.0 in `~/.workbuddy/skills/humanizer` and `~/.agents/skills/humanizer`. The tool checked all three upstream blob IDs before copying. Both installed payloads matched the repository byte for byte.
- WorkBuddy's local catalog configuration watches `~/.workbuddy/skills`. Cursor's local user-level root and the installed DeepSeek Harness filesystem provider both include `~/.agents/skills`. No higher-priority Humanizer copy was found in the checked user roots.
- Codex app-server `skills/list` with forced reload returned exactly one enabled, user-scoped `humanizer` from the shared path under the regular Codex home and the enabled T3 Code Codex provider's shadow home. WorkBuddy, Cursor, and DSH were verified at the discovery-path and payload level.
