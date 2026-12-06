from pathlib import Path

from jinja2 import Environment, PackageLoader

from code_engine.config import ProjectConfig
from code_engine.errors import SettingsError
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
    if not settings["enabled"]:
        return ""
    width = settings["width"]
    if not isinstance(width, int) or width < 3:
        raise BannerError(f"banner width must be an integer of at least 3, got {width!r}")
    char = settings["char"]
    if not isinstance(char, str) or len(char) != 1:
        raise BannerError(f"banner char must be a single character, got {char!r}")
    return f"//{char * (width - 2)}\n"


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


def _member_view(member: dict, style: str) -> dict:
    params = ", ".join(f"{p['type']} {p['name']}" for p in member.get("params", []))
    doc = comment(style, _member_doc_lines(member), indent="    ")
    return {"name": member["name"], "returns": member["returns"], "params": params, "doc": doc}


def _class_view(cls: dict, style: str) -> dict:
    doc = comment(style, [f"@brief {cls['doc']}"] if cls.get("doc") else [], indent="")
    return {
        "name": cls["name"],
        "doc": doc,
        "members": [_member_view(m, style) for m in cls["members"]],
    }


def render_feature(spec: dict, config: ProjectConfig) -> dict[str, str]:
    style = resolve_style(spec.get("doc_style"), config.doc_style)
    banner = _banner(spec, config)
    outputs = {}
    for file in spec["files"]:
        classes = [_class_view(cls, style) for cls in file["classes"]]
        for ext, template in (("hpp", "header.hpp.j2"), ("cpp", "source.cpp.j2")):
            name = f"{file['name']}.{ext}"
            context = {
                "namespace": spec["namespace"],
                "file": file["name"],
                "file_header": _file_header(name, file.get("doc"), style, banner),
                "classes": classes,
            }
            outputs[name] = _template(template, config.template_overrides).render(context)
    return outputs
