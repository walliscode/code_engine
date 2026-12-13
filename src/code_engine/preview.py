"""Plan a run's file writes, and confirm each change before it is made.

A change is a file the run would create or overwrite. Files whose content is already
correct are unchanged and never prompted. Each change is confirmed on its own; only
a "y" answer writes it, so a missing or closed input writes nothing.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import TextIO


@dataclass(frozen=True)
class Change:
    name: str
    action: str
    content: bytes
    removed_bodies: tuple[tuple[str, str], ...] = ()


def plan_changes(
    out: Path, outputs: dict[str, str], removed_bodies: dict[str, list[tuple[str, str]]] | None = None
) -> list[Change]:
    removed_bodies = removed_bodies or {}
    changes = []
    for name, text in outputs.items():
        content = text.encode("utf-8")
        path = out / name
        if not path.exists():
            action = "create"
        elif path.read_bytes() != content:
            action = "overwrite"
        else:
            action = "unchanged"
        changes.append(Change(name, action, content, tuple(removed_bodies.get(name, []))))
    return changes


def confirm(change: Change, stdin: TextIO, stdout: TextIO) -> bool:
    stdout.write(f"Apply {change.action} {change.name}? [y/N] ")
    stdout.flush()
    try:
        answer = stdin.readline()
    except ValueError:
        return False
    return answer.strip() == "y"
