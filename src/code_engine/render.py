from pathlib import Path

from jinja2 import Environment, PackageLoader

from code_engine.config import ProjectConfig

_env = Environment(
    loader=PackageLoader("code_engine", "templates"),
    keep_trailing_newline=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def _member_view(member: dict) -> dict:
    params = ", ".join(f"{p['type']} {p['name']}" for p in member.get("params", []))
    return {"name": member["name"], "returns": member["returns"], "params": params}


def _template(name: str, overrides: dict[str, Path]):
    if name in overrides:
        return _env.from_string(overrides[name].read_text())
    return _env.get_template(name)


def render_feature(spec: dict, config: ProjectConfig) -> dict[str, str]:
    outputs = {}
    for file in spec["files"]:
        classes = [
            {"name": cls["name"], "members": [_member_view(m) for m in cls["members"]]}
            for cls in file["classes"]
        ]
        context = {"namespace": spec["namespace"], "file": file["name"], "classes": classes}
        outputs[f"{file['name']}.hpp"] = _template("header.hpp.j2", config.template_overrides).render(context)
        outputs[f"{file['name']}.cpp"] = _template("source.cpp.j2", config.template_overrides).render(context)
    return outputs
