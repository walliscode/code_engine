"""File roles in a library: public or private.

A file's role defaults from its library-relative path. Files under `include/` are
public; every other file is private. An explicit `role` in the spec overrides the default.
"""

from pathlib import PurePosixPath

ROLES = ("public", "private")


def role_for(name: str, explicit: str | None) -> str:
    if explicit is not None:
        return explicit
    parts = PurePosixPath(name).parts
    return "public" if len(parts) > 1 and parts[0] == "include" else "private"
