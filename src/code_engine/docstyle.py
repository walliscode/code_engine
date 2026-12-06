from code_engine.errors import SettingsError

"""Doxygen comment styles.

Each style differs only in delimiters. The tags inside the comment are the same.
"""

DEFAULT_STYLE = "javadoc"

STYLES: dict[str, dict[str, str | None]] = {
    "javadoc": {"open": "/**", "prefix": " * ", "close": " */"},
    "qt": {"open": "/*!", "prefix": " * ", "close": " */"},
    "triple_slash": {"open": None, "prefix": "/// ", "close": None},
    "bang": {"open": None, "prefix": "//! ", "close": None},
}


def unknown_style_message(where: str, value: object) -> str:
    return f"{where}: unknown doc style {value!r}; valid styles: {', '.join(STYLES)}"


class DocStyleError(SettingsError):
    pass


def resolve_style(spec_style: str | None, project_style: str | None) -> str:
    """Pick the style: spec, then project config, then the default. Raises DocStyleError if unknown."""
    name = spec_style or project_style or DEFAULT_STYLE
    if name not in STYLES:
        raise DocStyleError(unknown_style_message("doc_style", name))
    return name


def comment(style: str, lines: list[str], indent: str) -> str:
    """Wrap `lines` in the comment delimiters of `style`, indenting each line by `indent`.

    Returns an empty string when there are no lines, so undocumented items emit nothing.
    """
    if not lines:
        return ""
    rules = STYLES[style]
    body = [f"{indent}{rules['prefix']}{line}".rstrip() for line in lines]
    if rules["open"] is None:
        return "\n".join(body) + "\n"
    return "\n".join([f"{indent}{rules['open']}", *body, f"{indent}{rules['close']}"]) + "\n"
