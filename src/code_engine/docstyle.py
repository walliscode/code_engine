DEFAULT_STYLE = "javadoc"

STYLES: dict[str, dict[str, str | None]] = {
    "javadoc": {"open": "/**", "prefix": " * ", "close": " */"},
    "qt": {"open": "/*!", "prefix": " * ", "close": " */"},
    "triple_slash": {"open": None, "prefix": "/// ", "close": None},
    "bang": {"open": None, "prefix": "//! ", "close": None},
}


from code_engine.config import SettingsError


class DocStyleError(SettingsError):
    pass


def resolve_style(spec_style: str | None, project_style: str | None) -> str:
    name = spec_style or project_style or DEFAULT_STYLE
    if name not in STYLES:
        valid = ", ".join(STYLES)
        raise DocStyleError(f"unknown doc style {name!r}; valid styles: {valid}")
    return name


def comment(style: str, lines: list[str], indent: str) -> str:
    if not lines:
        return ""
    rules = STYLES[style]
    body = [f"{indent}{rules['prefix']}{line}".rstrip() for line in lines]
    if rules["open"] is None:
        return "\n".join(body) + "\n"
    return "\n".join([f"{indent}{rules['open']}", *body, f"{indent}{rules['close']}"]) + "\n"
