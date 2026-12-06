"""Find and read the bodies of functions in a generated source file.

The engine writes each body as an empty `{` `}` pair. People or AI fill the
body in later, and regeneration must keep that code. A body is found by its
key, `Class::name(types)` for members or `name(types)` for free functions,
where types are taken with their parameter names and all whitespace removed.
So renaming a parameter keeps the body, but changing a type does not.

libclang is used only for tokenizing. Tokens don't depend on the code
compiling, so this works even though the generated code isn't self-contained.
"""

import clang.cindex as ci

_PUNCTUATION = ci.TokenKind.PUNCTUATION
_IDENTIFIER = ci.TokenKind.IDENTIFIER
_KEYWORD = ci.TokenKind.KEYWORD


def body_key(class_name: str | None, name: str, param_types: list[str]) -> str:
    types = ",".join(_squash(t) for t in param_types)
    prefix = f"{class_name}::" if class_name else ""
    return f"{prefix}{name}({types})"


def read_bodies(source: bytes) -> dict[str, str]:
    """Return each function definition's body text, keyed by body_key. The text is what sits between the braces."""
    tu = ci.Index.create().parse("body.cpp", args=["-x", "c++", "-fsyntax-only"], unsaved_files=[("body.cpp", source)])
    tokens = [t for t in tu.get_tokens(extent=tu.cursor.extent) if t.kind != ci.TokenKind.COMMENT]
    bodies: dict[str, str] = {}
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not _is(token, "{") or index == 0 or not _is(tokens[index - 1], ")"):
            index += 1
            continue
        key = _signature(tokens, index)
        close = _matching_close(tokens, index)
        if key is None or close is None:
            index += 1
            continue
        text = source[token.extent.end.offset : tokens[close].extent.start.offset].decode("utf-8")
        bodies.setdefault(key, text)
        index = close + 1
    return bodies


def is_empty(body: str) -> bool:
    return body.strip() == ""


def _signature(tokens: list, open_brace: int) -> str | None:
    close_paren = open_brace - 1
    depth = 0
    for i in range(close_paren, -1, -1):
        if _is(tokens[i], ")"):
            depth += 1
        elif _is(tokens[i], "("):
            depth -= 1
            if depth == 0:
                return _key_from_parens(tokens, i, close_paren)
    return None


def _key_from_parens(tokens: list, open_paren: int, close_paren: int) -> str | None:
    if open_paren < 1 or tokens[open_paren - 1].kind not in (_IDENTIFIER, _KEYWORD):
        return None
    name = tokens[open_paren - 1].spelling
    class_name = None
    if open_paren >= 3 and _is(tokens[open_paren - 2], "::"):
        class_name = tokens[open_paren - 3].spelling
    params = _split_params(tokens[open_paren + 1 : close_paren])
    return body_key(class_name, name, [_param_type(p) for p in params])


def _split_params(tokens: list) -> list[list]:
    groups: list[list] = [[]]
    depth = 0
    for token in tokens:
        if token.spelling in ("<", "(", "["):
            depth += 1
        elif token.spelling in (">", ")", "]"):
            depth -= 1
        if depth == 0 and _is(token, ","):
            groups.append([])
        else:
            groups[-1].append(token)
    return [group for group in groups if group]


def _param_type(param: list) -> str:
    """Drop the trailing parameter name, if there is one, and return the type text."""
    if len(param) > 1 and param[-1].kind == _IDENTIFIER and not _is(param[-2], "::"):
        param = param[:-1]
    return "".join(token.spelling for token in param)


def _matching_close(tokens: list, open_brace: int) -> int | None:
    depth = 0
    for i in range(open_brace, len(tokens)):
        if _is(tokens[i], "{"):
            depth += 1
        elif _is(tokens[i], "}"):
            depth -= 1
            if depth == 0:
                return i
    return None


def _is(token, spelling: str) -> bool:
    return token.kind == _PUNCTUATION and token.spelling == spelling


def _squash(text: str) -> str:
    return "".join(text.split())
