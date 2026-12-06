from jinja2 import Environment, PackageLoader

_env = Environment(
    loader=PackageLoader("code_engine", "templates"),
    keep_trailing_newline=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def _member_view(member: dict) -> dict:
    params = ", ".join(f"{p['type']} {p['name']}" for p in member.get("params", []))
    return {"name": member["name"], "returns": member["returns"], "params": params}


def render_feature(spec: dict) -> dict[str, str]:
    outputs = {}
    for file in spec["files"]:
        classes = [
            {"name": cls["name"], "members": [_member_view(m) for m in cls["members"]]}
            for cls in file["classes"]
        ]
        context = {"namespace": spec["namespace"], "file": file["name"], "classes": classes}
        outputs[f"{file['name']}.hpp"] = _env.get_template("header.hpp.j2").render(context)
        outputs[f"{file['name']}.cpp"] = _env.get_template("source.cpp.j2").render(context)
    return outputs
