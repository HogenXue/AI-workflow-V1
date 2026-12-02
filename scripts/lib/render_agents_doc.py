#!/usr/bin/env python3
"""Render global agent instruction documents with managed block preservation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


START_MARKER = "<!-- AI-WORKFLOW:START -->"
END_MARKER = "<!-- AI-WORKFLOW:END -->"
UNCHANGED_EXIT = 10
ANTIGRAVITY_FRONTMATTER = (
    "---\n"
    "trigger: always_on\n"
    "description: AI-workflow instructions\n"
    "---\n\n"
)


def build_managed_block(template_text: str) -> str:
    body = template_text.rstrip("\r\n")
    return f"{START_MARKER}\n{body}\n{END_MARKER}\n"


def render_document(
    template_text: str,
    existing_text: str | None,
    *,
    antigravity_rule: bool = False,
    target_label: str = "<target>",
) -> tuple[str, bool]:
    """Return (rendered_text, preserved_custom_instructions)."""
    if antigravity_rule:
        return ANTIGRAVITY_FRONTMATTER + template_text, False

    managed_block = build_managed_block(template_text)
    if existing_text is None:
        return managed_block, False

    lines = existing_text.splitlines(keepends=True)
    starts = [index for index, line in enumerate(lines) if line.strip() == START_MARKER]
    ends = [index for index, line in enumerate(lines) if line.strip() == END_MARKER]

    if starts or ends:
        if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
            raise ValueError(
                f"malformed AI-WORKFLOW managed block markers in {target_label}"
            )
        prefix = "".join(lines[: starts[0]])
        suffix = "".join(lines[ends[0] + 1 :])
        return prefix + managed_block + suffix, False

    if not existing_text.strip() or existing_text.strip() == template_text.strip():
        return managed_block, False

    separator = "" if existing_text.startswith(("\n", "\r\n")) else "\n"
    return managed_block + separator + existing_text, True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--output", default=None)
    parser.add_argument("--antigravity-rule", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    source = Path(args.source)
    target = Path(args.target)

    try:
        template_text = source.read_text(encoding="utf-8")
        existing_bytes: bytes | None = None
        existing_text: str | None = None
        if target.exists() and not target.is_symlink():
            if target.is_dir():
                raise ValueError(f"target is a directory: {target}")
            existing_bytes = target.read_bytes()
            existing_text = existing_bytes.decode("utf-8")

        rendered, preserved_custom = render_document(
            template_text,
            existing_text,
            antigravity_rule=args.antigravity_rule,
            target_label=str(target),
        )
        rendered_bytes = rendered.encode("utf-8")
        if existing_bytes is not None and existing_bytes == rendered_bytes:
            return UNCHANGED_EXIT

        if preserved_custom:
            print(
                "NOTE: preserved existing custom instructions outside AI-WORKFLOW managed block"
            )
        if not args.dry_run and args.output:
            with open(args.output, "wb") as stream:
                stream.write(rendered_bytes)
        return 0
    except (ValueError, UnicodeDecodeError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
