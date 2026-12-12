"""Turn a validated spec into header and source text.

Rendering is pure: it reads templates and returns strings. It never touches
the output directory, so a failure here leaves nothing half-written.
"""

import re
from pathlib import Path

from jinja2 import Environment, PackageLoader

from code_engine.config import ProjectConfig
from code_engine.errors import SettingsError
from code_engine.validate import DEFAULT_STANDARD
from code_engine.validate import banner_errors
from code_engine.bodies import body_key, chosen_body, has_conflict
from code_engine.docstyle import comment, resolve_style

_env = Environment(
    loader=PackageLoader("code_engine", "templates"),
    keep_trailing_newline=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


BANNER_DEFAULTS = {"enabled": False, "char": "/", "width": 48}


class BannerError(SettingsError):
    pass


def _banner(spec: dict, config: ProjectConfig) -> str:
    settings = {**BANNER_DEFAULTS, **config.banner, **(spec.get("banner") or {})}
    errors = banner_errors(settings, "banner")
    if errors:
        raise BannerError(errors[0])
    if not settings["enabled"]:
        return ""
    return f"{settings['char'] * settings['width']}\n"


def _file_header(name: str, doc: str | None, style: str, banner: str) -> str:
    block = comment(style, [f"@file {name}", *([f"@brief {doc}"] if doc else [])], indent="")
    return f"{banner}{block}{banner}"


def _template(name: str, overrides: dict[str, Path]):
    if name in overrides:
        return _env.from_string(overrides[name].read_text())
    return _env.get_template(name)


def _member_doc_lines(member: dict) -> list[str]:
    lines = [f"@brief {member['doc']}"] if member.get("doc") else []
    lines += [f"@param {p['name']} {p['doc']}" for p in member.get("params", []) if p.get("doc")]
    if member.get("return_doc"):
        lines.append(f"@return {member['return_doc']}")
    return lines


EMPTY_BODY = "\n"
CMAKE_FILE = "CMakeLists.txt"


def _output_path(file: dict, ext: str) -> str:
    """Path relative to the library: a public header goes in include/, everything else at the root."""
    name = f"{file['name']}.{ext}"
    if ext == "hpp" and file["role"] == "public":
        return f"include/{name}"
    return name


def output_paths(spec: dict) -> list[str]:
    """Every path, relative to the library, that generating this spec writes."""
    paths = [CMAKE_FILE]
    for file in spec["files"]:
        paths += [_output_path(file, "hpp"), _output_path(file, "cpp")]
    return paths


CMAKE_SET_NAMES = {"library_public_headers": "public", "library_private_headers": "private", "SOURCES": "sources"}


def cmake_sets(spec: dict) -> dict[str, list[str]]:
    files = spec["files"]
    return {
        "public": sorted(_output_path(f, "hpp") for f in files if f["role"] == "public"),
        "private": sorted(_output_path(f, "hpp") for f in files if f["role"] == "private"),
        "sources": sorted(_output_path(f, "cpp") for f in files),
    }


def _cxx_standard(spec: dict) -> str | None:
    return spec["standard"].removeprefix("c++") if spec.get("standard") else None


def _render_cmake(name: str, sets: dict[str, list[str]], cxx_standard: str | None, config: ProjectConfig) -> str:
    context = {
        "name": name,
        "public_headers": sets["public"],
        "private_headers": sets["private"],
        "sources": sets["sources"],
        "cxx_standard": cxx_standard,
    }
    return _template("CMakeLists.txt.j2", config.template_overrides).render(context)


def _cmake_lists(spec: dict, config: ProjectConfig) -> str:
    return _render_cmake(spec["library"]["name"], cmake_sets(spec), _cxx_standard(spec), config)


def parse_cmake(text: str) -> dict:
    """Read the file sets and CXX_STANDARD back out of a CMakeLists.txt this engine wrote."""
    sets: dict[str, list[str]] = {"public": [], "private": [], "sources": []}
    standard = None
    current: str | None = None
    in_files = False
    for line in text.splitlines():
        set_match = re.match(r"\s+FILE_SET (\S+)", line)
        if set_match:
            current = CMAKE_SET_NAMES.get(set_match.group(1))
            in_files = False
            continue
        if line.strip() == "FILES":
            in_files = current is not None
            continue
        if in_files and current is not None and line.startswith("      "):
            sets[current].append(line.strip())
            continue
        in_files = False
        standard_match = re.match(r"set_target_properties\(\S+ PROPERTIES CXX_STANDARD (\d+)\)", line)
        if standard_match:
            standard = standard_match.group(1)
    return {"sets": sets, "standard": standard}


def extend_cmake(spec: dict, config: ProjectConfig, existing: str) -> tuple[str, list[str]]:
    """Merge this spec's files into an existing CMakeLists.txt.

    Extend rewrites the file from the template, so it only proceeds when the existing file is exactly
    what the template would write for its own parsed contents. A hand edit, or a template override
    that changes the layout, is refused rather than dropped.
    """
    name = spec["library"]["name"]
    old = parse_cmake(existing)
    if _render_cmake(name, old["sets"], old["standard"], config) != existing:
        return existing, [f"{CMAKE_FILE}: not written by code_engine, so it cannot be extended; regenerate it or edit it by hand"]
    new = cmake_sets(spec)
    merged = {key: sorted(set(old["sets"][key]) | set(new[key])) for key in new}
    return _render_cmake(name, merged, _cxx_standard(spec) or old["standard"], config), []


def _member_view(
    member: dict,
    style: str,
    indent: str,
    class_name: str | None,
    bodies: dict[str, list[str]],
    used: set[str],
) -> dict:
    params = ", ".join(f"{p['type']} {p['name']}" for p in member.get("params", []))
    doc = comment(style, _member_doc_lines(member), indent=indent)
    key = body_key(class_name, member["name"], [p["type"] for p in member.get("params", [])])
    used.add(key)
    body = chosen_body(bodies.get(key, [])) or EMPTY_BODY
    return {"name": member["name"], "returns": member["returns"], "params": params, "doc": doc, "body": "{" + body + "}"}


def _class_view(cls: dict, style: str, bodies: dict[str, list[str]], used: set[str]) -> dict:
    doc = comment(style, [f"@brief {cls['doc']}"] if cls.get("doc") else [], indent="")
    return {
        "name": cls["name"],
        "doc": doc,
        "members": [_member_view(m, style, "    ", cls["name"], bodies, used) for m in cls.get("members", [])],
    }


def render_feature(
    spec: dict,
    config: ProjectConfig,
    existing_bodies: dict[str, dict[str, list[str]]] | None = None,
) -> tuple[dict[str, str], list[str]]:
    """Render every file in the spec.

    Returns the output content by path relative to the library, and the problems that stop the run. `existing_bodies`
    maps each output `.cpp` name to the bodies already in it, so their code is kept. A body with code
    that no declaration in the spec claims is an orphan, reported rather than discarded.

    Expects a spec that has already passed validate_spec.
    """
    existing_bodies = existing_bodies or {}
    style = resolve_style(spec.get("doc_style"), config.doc_style)
    banner = _banner(spec, config)
    outputs = {}
    problems: list[str] = []
    for file in spec["files"]:
        cpp_name = f"{file['name']}.cpp"
        bodies = existing_bodies.get(cpp_name, {})
        used: set[str] = set()
        classes = [_class_view(cls, style, bodies, used) for cls in file.get("classes", [])]
        functions = [_member_view(fn, style, "", None, bodies, used) for fn in file.get("functions", [])]
        problems += [
            f"{cpp_name}: body for {key} has no matching declaration in the spec; move or remove it, then regenerate"
            for key, texts in bodies.items()
            if key not in used and chosen_body(texts)
        ]
        problems += [
            f"{cpp_name}: more than one body with code for {key}; keep one, then regenerate"
            for key, texts in bodies.items()
            if key in used and has_conflict(texts)
        ]
        for ext, template in (("hpp", "header.hpp.j2"), ("cpp", "source.cpp.j2")):
            name = f"{file['name']}.{ext}"
            context = {
                "namespace": spec["namespace"],
                "file": file["name"],
                "file_header": _file_header(name, file.get("doc"), style, banner),
                "classes": classes,
                "functions": functions,
                "standard": spec.get("standard") or DEFAULT_STANDARD,
            }
            outputs[_output_path(file, ext)] = _template(template, config.template_overrides).render(context)
    outputs[CMAKE_FILE] = _cmake_lists(spec, config)
    return outputs, problems
