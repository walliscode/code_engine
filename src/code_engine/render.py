"""Turn a validated spec into header and source text.

Rendering is pure: it reads templates and returns strings. It never touches
the output directory, so a failure here leaves nothing half-written.
"""

from pathlib import Path

from jinja2 import Environment, PackageLoader

from code_engine.config import ProjectConfig
from code_engine.errors import SettingsError
from code_engine.validate import DEFAULT_STANDARD
from code_engine.validate import banner_errors
from code_engine.bodies import body_key, chosen_body, has_conflict, key_name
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
    for file in spec.get("files", []):
        paths += [_output_path(file, "hpp"), _output_path(file, "cpp")]
    return paths


def cmake_sets(spec: dict) -> dict[str, list[str]]:
    files = spec["files"]
    return {
        "public": sorted(_output_path(f, "hpp") for f in files if f["role"] == "public"),
        "private": sorted(_output_path(f, "hpp") for f in files if f["role"] == "private"),
        "sources": sorted(_output_path(f, "cpp") for f in files),
    }


def cxx_standard(spec: dict) -> str | None:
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
    return _render_cmake(spec["library"]["name"], cmake_sets(spec), cxx_standard(spec), config)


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
) -> tuple[dict[str, str], list[str], dict[str, list[tuple[str, str]]]]:
    """Render every file in the spec.

    Returns the output content by path relative to the library, the problems that stop the run, and the bodies
    that the run would delete, by `.cpp` name. `existing_bodies` maps each output `.cpp` name to the bodies
    already in it, so their code is kept. A body with code that no declaration claims is an orphan. If a declaration
    with the same class and name is still in the spec, the body is removed with its old signature (returned, so the
    caller can show or confirm it). Any other orphan is reported as a problem rather than discarded.

    Expects a spec that has already passed validate_spec.
    """
    existing_bodies = existing_bodies or {}
    style = resolve_style(spec.get("doc_style"), config.doc_style)
    banner = _banner(spec, config)
    outputs = {}
    problems: list[str] = []
    removed: dict[str, list[tuple[str, str]]] = {}
    for file in spec["files"]:
        cpp_name = f"{file['name']}.cpp"
        bodies = existing_bodies.get(cpp_name, {})
        used: set[str] = set()
        classes = [_class_view(cls, style, bodies, used) for cls in file.get("classes", [])]
        functions = [_member_view(fn, style, "", None, bodies, used) for fn in file.get("functions", [])]
        declared = {
            key_name(body_key(cls["name"], m["name"], []))
            for cls in file.get("classes", [])
            for m in cls.get("members", [])
        }
        declared |= {key_name(body_key(None, fn["name"], [])) for fn in file.get("functions", [])}
        for key, texts in bodies.items():
            code = chosen_body(texts)
            if key in used or not code:
                continue
            if key.endswith(")") and key_name(key) in declared:
                removed.setdefault(cpp_name, []).append((key, code))
            else:
                problems.append(
                    f"{cpp_name}: body for {key} has no matching declaration in the spec; "
                    "move or remove it, then regenerate"
                )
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
    return outputs, problems, removed
