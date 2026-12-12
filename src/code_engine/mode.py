"""Check a run's mode against whether its library already exists.

Every generation run writes CMakeLists.txt into the library, so that file's presence
is what makes a library exist. `create` refuses an existing library, and `update`
requires one. `extend` and `delete` are valid values that are not built yet.
"""

from pathlib import Path

CMAKE_FILE = "CMakeLists.txt"
BUILT_MODES = ("create", "update")


def mode_errors(mode: str, library_dir: Path, library_label: str, spec_path: Path) -> list[str]:
    if mode not in BUILT_MODES:
        return [f"{spec_path}: mode {mode!r} is not built yet"]
    exists = (library_dir / CMAKE_FILE).exists()
    if mode == "create" and exists:
        return [
            f"{spec_path}: library {library_label} already exists ({CMAKE_FILE} is present); "
            "set mode: update to change it"
        ]
    if mode == "update" and not exists:
        return [f"{spec_path}: library {library_label} does not exist; set mode: create to make it"]
    return []
