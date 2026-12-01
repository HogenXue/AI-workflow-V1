"""Render the global source as one native Antigravity always-on rule."""
import os
from pathlib import Path
import shutil
import sys
import tempfile


def render(source: Path, target: Path) -> None:
    body = source.read_text(encoding='utf-8')
    content = ('---\ntrigger: always_on\n'
               'description: Trellis workflow ownership and shared AI working principles.\n---\n\n' + body)
    fd, temporary = tempfile.mkstemp(prefix='.ai-workflow-rule.', dir=target.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(content)
        if target.exists():
            shutil.copymode(target, temporary)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == '__main__':
    render(Path(sys.argv[1]), Path(sys.argv[2]))
