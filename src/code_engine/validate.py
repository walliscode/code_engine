"""Schema checks for a parsed spec.

Every check collects an error rather than stopping at the first one, so one
run reports all problems. Each message names its location with a dotted path,
for example `files[0].classes[0].members[0].params[0].type`.
"""

from pathlib import PurePosixPath
from typing import Any

from code_engine.docstyle import STYLES, unknown_style_message

STANDARDS = ("c++11", "c++14", "c++17", "c++20", "c++23")
DEFAULT_STANDARD = "c++17"

SPEC_FIELDS = {"library", "namespace", "mode", "doc_style", "banner", "standard", "files"}
MODES = ("create", "update", "extend", "delete", "delete-library")
SPEC_REQUIRED = {"library", "namespace", "files"}
LIBRARY_FIELDS = {"name", "parent"}
LIBRARY_REQUIRED = {"name", "parent"}
BANNER_FIELDS = {"enabled", "char", "width"}
ROLES = ("public", "private")
FILE_FIELDS = {"name", "role", "doc", "classes", "functions"}
FILE_REQUIRED = {"name", "role"}
CLASS_FIELDS = {"name", "doc", "members"}
CLASS_REQUIRED = {"name"}
MEMBER_FIELDS = {"name", "doc", "returns", "return_doc", "params"}
MEMBER_REQUIRED = {"name", "returns"}
PARAM_FIELDS = {"name", "type", "doc"}
PARAM_REQUIRED = {"name", "type"}


def validate_spec(spec: Any) -> list[str]:
    """Return every schema error in the spec, or an empty list if it is valid."""
    if not isinstance(spec, dict):
        return ["spec must be a mapping"]
    errors: list[str] = []
    _fields(spec, "", SPEC_FIELDS, _required_fields(spec.get("mode")), errors)
    if "library" in spec:
        errors += _library_errors(spec["library"], "library")
    if spec.get("mode") is not None and spec["mode"] not in MODES:
        errors.append(f"mode: must be one of {', '.join(MODES)}, got {spec['mode']!r}")
    if spec.get("doc_style") is not None and spec["doc_style"] not in STYLES:
        errors.append(unknown_style_message("doc_style", spec["doc_style"]))
    if "banner" in spec:
        errors += banner_errors(spec["banner"], "banner")
    if spec.get("standard") is not None and spec["standard"] not in STANDARDS:
        errors.append(f"standard: unknown C++ standard {spec['standard']!r}; valid standards: {', '.join(STANDARDS)}")
    files = spec.get("files")
    if "files" in spec and not isinstance(files, list):
        errors.append("files: expected a list")
        return errors
    seen_files: dict[str, str] = {}
    seen_classes: dict[str, str] = {}
    for i, file in enumerate(files or []):
        path = f"files[{i}]"
        if not _mapping(file, path, errors):
            continue
        _fields(file, path, FILE_FIELDS, FILE_REQUIRED, errors)
        if isinstance(file.get("name"), str) and ("/" in file["name"] or "\\" in file["name"]):
            errors.append(f"{path}.name: must be a bare name with no slashes, got {file['name']!r}")
        if "role" in file and file["role"] not in ROLES:
            errors.append(f"{path}.role: must be one of {', '.join(ROLES)}, got {file['role']!r}")
        _unique(file.get("name"), path, seen_files, "file name", errors)
        classes = file.get("classes")
        if "classes" in file and not isinstance(classes, list):
            errors.append(f"{path}.classes: expected a list")
            continue
        for j, cls in enumerate(classes or []):
            _class(cls, f"{path}.classes[{j}]", seen_classes, errors)
        functions = file.get("functions")
        if "functions" in file and not isinstance(functions, list):
            errors.append(f"{path}.functions: expected a list")
            continue
        for k, fn in enumerate(functions or []):
            _member(fn, f"{path}.functions[{k}]", {}, errors, kind="function name", seen_names=seen_classes)
    return errors


def _required_fields(mode: Any) -> set[str]:
    """Delete-library needs only its library; delete needs the files it lists; other modes generate output."""
    if mode == "delete-library":
        return {"library"}
    if mode == "delete":
        return {"library", "files"}
    return SPEC_REQUIRED


def _library_errors(library: Any, path: str) -> list[str]:
    if not isinstance(library, dict):
        return [f"{path}: expected a mapping"]
    errors: list[str] = []
    _fields(library, path, LIBRARY_FIELDS, LIBRARY_REQUIRED, errors)
    name = library.get("name")
    if "name" in library and (not isinstance(name, str) or not name or "/" in name or name in (".", "..")):
        errors.append(f"{path}.name: must be a single directory name, got {name!r}")
    parent = library.get("parent")
    if "parent" in library and (not isinstance(parent, str) or not parent or not _is_relative(parent)):
        errors.append(f"{path}.parent: must be a relative directory inside the repo, got {parent!r}")
    return errors


def _is_relative(path: str) -> bool:
    candidate = PurePosixPath(path)
    return not candidate.is_absolute() and ".." not in candidate.parts and "\\" not in path


def _class(cls: Any, path: str, seen_classes: dict[str, str], errors: list[str]) -> None:
    if not _mapping(cls, path, errors):
        return
    _fields(cls, path, CLASS_FIELDS, CLASS_REQUIRED, errors)
    _unique(cls.get("name"), path, seen_classes, "class name", errors)
    members = cls.get("members")
    if "members" in cls and not isinstance(members, list):
        errors.append(f"{path}.members: expected a list")
        return
    seen_members: dict[str, str] = {}
    for k, member in enumerate(members or []):
        _member(member, f"{path}.members[{k}]", seen_members, errors)


def _member(
    member: Any,
    path: str,
    seen_members: dict[str, str],
    errors: list[str],
    kind: str = "member name",
    seen_names: dict[str, str] | None = None,
) -> None:
    if not _mapping(member, path, errors):
        return
    _fields(member, path, MEMBER_FIELDS, MEMBER_REQUIRED, errors)
    _unique(member.get("name"), path, seen_names if seen_names is not None else seen_members, kind, errors)
    params = member.get("params")
    if "params" in member and not isinstance(params, list):
        errors.append(f"{path}.params: expected a list")
        return
    seen_params: dict[str, str] = {}
    for m, param in enumerate(params or []):
        param_path = f"{path}.params[{m}]"
        if not _mapping(param, param_path, errors):
            continue
        _fields(param, param_path, PARAM_FIELDS, PARAM_REQUIRED, errors)
        _unique(param.get("name"), param_path, seen_params, "parameter name", errors)


def banner_errors(banner: Any, path: str) -> list[str]:
    """Check banner settings. Shared by spec validation, config validation, and rendering."""
    if not isinstance(banner, dict):
        return [f"{path}: expected a mapping"]
    errors: list[str] = []
    _fields(banner, path, BANNER_FIELDS, set(), errors)
    if "enabled" in banner and not isinstance(banner["enabled"], bool):
        errors.append(f"{path}.enabled: expected true or false")
    if "char" in banner and banner["char"] != "/":
        errors.append(f"{path}.char: must be '/', got {banner['char']!r}")
    width = banner.get("width")
    if "width" in banner and (isinstance(width, bool) or not isinstance(width, int) or width < 3):
        errors.append(f"{path}.width: must be an integer of at least 3, got {width!r}")
    return errors


def _fields(node: dict, path: str, allowed: set[str], required: set[str], errors: list[str]) -> None:
    prefix = f"{path}." if path else ""
    for key in node:
        if key not in allowed:
            errors.append(f"{prefix}{key}: unknown field")
    for key in sorted(required - node.keys()):
        errors.append(f"{prefix}{key}: required field is missing")


def _mapping(node: Any, path: str, errors: list[str]) -> bool:
    if isinstance(node, dict):
        return True
    errors.append(f"{path}: expected a mapping")
    return False


def _unique(name: Any, path: str, seen: dict[str, str], kind: str, errors: list[str]) -> None:
    if name is None:
        return
    if name in seen:
        errors.append(f"{path}: duplicate {kind} {name!r} (first declared at {seen[name]})")
    else:
        seen[name] = path
