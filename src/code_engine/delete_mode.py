"""Plan the delete modes: remove a spec's listed files, or the whole library.

`delete` removes the files a spec lists and drops them from CMakeLists.txt. Nothing else
in the library is touched. A listed file that is not on disk is skipped. A refused
CMakeLists.txt stops the run before any change is planned.

`delete-library` removes everything in the library directory, including hand-written
files the spec never names, and then the directory itself. Every item is previewed.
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


def plan_delete_library(library_dir: Path) -> list[Change]:
    files = sorted(p.relative_to(library_dir).as_posix() for p in library_dir.rglob("*") if p.is_file())
    dirs = sorted(
        (p.relative_to(library_dir).as_posix() for p in library_dir.rglob("*") if p.is_dir()),
        key=lambda name: (-name.count("/"), name),
    )
    return [Change(name, "delete", b"") for name in [*files, *dirs, "."]]
