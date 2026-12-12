"""Add a spec's files to an existing CMakeLists.txt, editing it in place.

Every line the engine does not own is kept as it is. A spec's entries go into the
matching FILE_SET's FILES list, sorted. A FILE_SET that is missing is written in the
layout the template uses. A run is refused when the target_sources block cannot be
found, or when the spec's standard differs from the file's CXX_STANDARD.

remove_cmake_entries is the inverse for delete: it drops the spec's entries from their
FILE_SET's FILES list and leaves every other line as it is.
"""

import re

from code_engine.render import CMAKE_FILE, cmake_sets, cxx_standard

SET_NAMES = {"public": "library_public_headers", "private": "library_private_headers", "sources": "SOURCES"}
ENTRY_INDENT = "      "
STANDARD_LINE = re.compile(r"set_target_properties\(\S+ PROPERTIES CXX_STANDARD (\S+)\)")


def extend_cmake(spec: dict, existing: str) -> tuple[str, list[str]]:
    lines = existing.splitlines(keepends=True)
    wanted = cxx_standard(spec)
    current = _standard_in(lines)
    if wanted is not None and wanted != current:
        return existing, [f"{CMAKE_FILE}: CXX_STANDARD is {current or 'not set'}, but the spec sets {wanted}; change the file by hand or regenerate it"]
    block = _target_sources_block(lines)
    if block is None:
        return existing, [f"{CMAKE_FILE}: no target_sources block found, so the spec's files cannot be added"]
    sets = cmake_sets(spec)
    try:
        for key in ("public", "private", "sources"):
            if sets[key]:
                _add_entries(lines, key, sets[key])
    except ValueError as error:
        return existing, [f"{CMAKE_FILE}: {error}, so the spec's files cannot be added"]
    return "".join(lines), []


def remove_cmake_entries(spec: dict, existing: str) -> tuple[str, list[str]]:
    lines = existing.splitlines(keepends=True)
    if _target_sources_block(lines) is None:
        return existing, [f"{CMAKE_FILE}: no target_sources block found, so the spec's files cannot be removed"]
    sets = cmake_sets(spec)
    for key in ("public", "private", "sources"):
        if sets[key]:
            _remove_entries(lines, key, sets[key])
    return "".join(lines), []


def _remove_entries(lines: list[str], key: str, paths: list[str]) -> None:
    block = _target_sources_block(lines)
    found = _find_file_set(lines, block, SET_NAMES[key]) if block is not None else None
    if found is not None:
        start, end = found
        lines[start:end] = [line for line in lines[start:end] if line.strip() not in paths]


def _standard_in(lines: list[str]) -> str | None:
    for line in lines:
        match = STANDARD_LINE.search(line)
        if match:
            return match.group(1)
    return None


def _target_sources_block(lines: list[str]) -> tuple[int, int] | None:
    start = next((i for i, line in enumerate(lines) if line.startswith("target_sources(")), None)
    if start is None:
        return None
    end = next((i for i in range(start, len(lines)) if lines[i].strip() == ")"), None)
    return (start, end) if end is not None else None


def _add_entries(lines: list[str], key: str, paths: list[str]) -> None:
    block = _target_sources_block(lines)
    if block is None:
        raise ValueError("no target_sources block found")
    name = SET_NAMES[key]
    found = _find_file_set(lines, block, name)
    if found is not None:
        start, end = found
        merged = sorted({line.strip() for line in lines[start:end]} | set(paths))
        lines[start:end] = [f"{ENTRY_INDENT}{path}\n" for path in merged]
        return
    if key == "sources":
        raise ValueError("target_sources has no FILE_SET SOURCES")
    private_line = _require_line(lines, block, "PRIVATE")
    if key == "public":
        set_lines = [
            "    FILE_SET library_public_headers TYPE HEADERS\n",
            "    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include\n",
            "    FILES\n",
        ]
        if _find_line(lines, block, "PUBLIC") is None:
            set_lines = ["  PUBLIC\n", *set_lines]
        lines[private_line:private_line] = set_lines + [f"{ENTRY_INDENT}{path}\n" for path in paths]
        return
    set_lines = ["    FILE_SET library_private_headers TYPE HEADERS\n", "    FILES\n"]
    lines[private_line + 1 : private_line + 1] = set_lines + [f"{ENTRY_INDENT}{path}\n" for path in paths]


def _find_file_set(lines: list[str], block: tuple[int, int], name: str) -> tuple[int, int] | None:
    start, end = block
    for i in range(start, end):
        if lines[i].split()[:2] == ["FILE_SET", name]:
            files = next((j for j in range(i + 1, end) if lines[j].strip() == "FILES"), None)
            if files is None:
                return None
            k = files + 1
            while k < end and lines[k].startswith(ENTRY_INDENT):
                k += 1
            return files + 1, k
    return None


def _find_line(lines: list[str], block: tuple[int, int], keyword: str) -> int | None:
    start, end = block
    return next((i for i in range(start, end) if lines[i].strip() == keyword), None)


def _require_line(lines: list[str], block: tuple[int, int], keyword: str) -> int:
    index = _find_line(lines, block, keyword)
    if index is None:
        raise ValueError(f"target_sources has no {keyword} line")
    return index
