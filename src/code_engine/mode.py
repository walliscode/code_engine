"""Check a run's mode against the library directory on disk.

Preconditions, checked before anything is written:
- create refuses a library directory that already exists
- update, extend, and delete refuse a library directory that is missing
- extend refuses when a file it would add already exists
A run that passes its preconditions is refused as not built yet for extend and delete.
"""

from pathlib import Path

CMAKE_FILE = "CMakeLists.txt"
BUILT_MODES = ("create", "update")
MODES = ("create", "update", "extend", "delete")


def mode_errors(
    mode: str, library_dir: Path, library_label: str, spec_path: Path, listed_paths: list[str]
) -> list[str]:
    if mode == "create":
        if library_dir.is_dir():
            return [
                f"{spec_path}: library {library_label} already exists; set mode: update to change it"
            ]
        return []
    if not library_dir.is_dir():
        return [f"{spec_path}: library {library_label} does not exist; set mode: create to make it"]
    if mode == "extend":
        added = [path for path in listed_paths if path != CMAKE_FILE]
        clashes = [path for path in added if (library_dir / path).exists()]
        if clashes:
            return [f"{spec_path}: {path} already exists in library {library_label}" for path in clashes]
    if mode in BUILT_MODES:
        return []
    return [f"{spec_path}: mode {mode!r} is not built yet"]
