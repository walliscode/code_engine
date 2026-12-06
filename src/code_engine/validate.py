from typing import Any

from code_engine.docstyle import STYLES

SPEC_FIELDS = {"feature", "namespace", "doc_style", "banner", "files"}
SPEC_REQUIRED = {"feature", "namespace", "files"}
BANNER_FIELDS = {"enabled", "char", "width"}
FILE_FIELDS = {"name", "doc", "classes"}
FILE_REQUIRED = {"name", "classes"}
CLASS_FIELDS = {"name", "doc", "members"}
CLASS_REQUIRED = {"name", "members"}
MEMBER_FIELDS = {"name", "doc", "returns", "return_doc", "params"}
MEMBER_REQUIRED = {"name", "returns"}
PARAM_FIELDS = {"name", "type", "doc"}
PARAM_REQUIRED = {"name", "type"}


def validate_spec(spec: Any) -> list[str]:
    if not isinstance(spec, dict):
        return ["spec must be a mapping"]
    errors: list[str] = []
    _fields(spec, "", SPEC_FIELDS, SPEC_REQUIRED, errors)
    if "doc_style" in spec and spec["doc_style"] not in STYLES:
        errors.append(_unknown_style("doc_style", spec["doc_style"]))
    if "banner" in spec:
        _banner(spec["banner"], "banner", errors)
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
        _unique(file.get("name"), path, seen_files, "file name", errors)
        classes = file.get("classes")
        if "classes" in file and not isinstance(classes, list):
            errors.append(f"{path}.classes: expected a list")
            continue
        for j, cls in enumerate(classes or []):
            _class(cls, f"{path}.classes[{j}]", seen_classes, errors)
    return errors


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


def _member(member: Any, path: str, seen_members: dict[str, str], errors: list[str]) -> None:
    if not _mapping(member, path, errors):
        return
    _fields(member, path, MEMBER_FIELDS, MEMBER_REQUIRED, errors)
    _unique(member.get("name"), path, seen_members, "member name", errors)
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


def _banner(banner: Any, path: str, errors: list[str]) -> None:
    if not _mapping(banner, path, errors):
        return
    _fields(banner, path, BANNER_FIELDS, set(), errors)
    if "enabled" in banner and not isinstance(banner["enabled"], bool):
        errors.append(f"{path}.enabled: expected true or false")
    if "char" in banner and banner["char"] != "/":
        errors.append(f"{path}.char: must be '/', got {banner['char']!r}")
    if "width" in banner and (not isinstance(banner["width"], int) or banner["width"] < 3):
        errors.append(f"{path}.width: must be an integer of at least 3, got {banner['width']!r}")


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


def _unknown_style(key: str, value: Any) -> str:
    return f"{key}: unknown doc style {value!r}; valid styles: {', '.join(STYLES)}"
