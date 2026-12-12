"""Plan the delete modes: remove a spec's listed files, or the whole library.

`delete` removes the files a spec lists and drops them from CMakeLists.txt. Nothing else
in the library is touched. A listed file that is not on disk is reported as unchanged.
A CMakeLists.txt that is missing its target_sources block, or cannot be read, stops the
run before any change is planned.

`delete-library` removes everything in the library directory, including hand-written
files the spec never names, then the directories, deepest first, then the library itself.
Every item is previewed and confirmed.
"""

from pathlib import Path

from code_engine.cmake_extend import remove_cmake_entries
from code_engine.preview import Change
from code_engine.render import CMAKE_FILE, output_paths


def plan_delete(spec: dict, library_dir: Path) -> tuple[list[Change], list[str]]:
    try:
        original = (library_dir / CMAKE_FILE).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return [], [f"{CMAKE_FILE}: cannot be read ({error}), so the spec's files cannot be removed"]
    text, problems = remove_cmake_entries(spec, original)
    if problems:
        return [], problems
    changes = [
        Change(path, "delete" if (library_dir / path).exists() else "unchanged", b"")
        for path in output_paths(spec)
        if path != CMAKE_FILE
    ]
    action = "unchanged" if text == original else "overwrite"
    changes.append(Change(CMAKE_FILE, action, text.encode("utf-8")))
    return changes, []


def plan_delete_library(library_dir: Path) -> list[Change]:
    everything = list(library_dir.rglob("*"))
    files = sorted((p for p in everything if p.is_file()), key=lambda p: p.as_posix())
    dirs = sorted((p for p in everything if p.is_dir()), key=lambda p: (-len(p.parts), p.as_posix()))
    return [
        *[Change(p.relative_to(library_dir).as_posix(), "delete", b"") for p in files],
        *[Change(p.relative_to(library_dir).as_posix(), "rmdir", b"") for p in dirs],
        Change(".", "rmdir", b""),
    ]
