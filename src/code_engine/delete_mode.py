"""Plan a delete run: remove the files a spec lists, and drop them from CMakeLists.txt.

Nothing else in the library is touched. A listed file that is not on disk is skipped.
A refused CMakeLists.txt stops the run before any change is planned.
"""

from pathlib import Path

from code_engine.cmake_extend import remove_cmake_entries
from code_engine.preview import Change
from code_engine.render import CMAKE_FILE, output_paths


def plan_delete(spec: dict, library_dir: Path) -> tuple[list[Change], list[str]]:
    original = (library_dir / CMAKE_FILE).read_text(encoding="utf-8")
    text, problems = remove_cmake_entries(spec, original)
    if problems:
        return [], problems
    changes = [
        Change(path, "delete", b"")
        for path in output_paths(spec)
        if path != CMAKE_FILE and (library_dir / path).exists()
    ]
    action = "unchanged" if text == original else "overwrite"
    changes.append(Change(CMAKE_FILE, action, text.encode("utf-8")))
    return changes, []
