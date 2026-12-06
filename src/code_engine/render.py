from pathlib import Path

from jinja2 import Environment, PackageLoader

from code_engine.config import ProjectConfig
from code_engine.docstyle import comment, resolve_style

_env = Environment(
    loader=PackageLoader("code_engine", "templates"),
    keep_trailing_newline=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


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
    outputs = {}
    for file in spec["files"]:
        classes = [_class_view(cls, style) for cls in file["classes"]]
        context = {"namespace": spec["namespace"], "file": file["name"], "classes": classes}
        outputs[f"{file['name']}.hpp"] = _template("header.hpp.j2", config.template_overrides).render(context)
        outputs[f"{file['name']}.cpp"] = _template("source.cpp.j2", config.template_overrides).render(context)
    return outputs
