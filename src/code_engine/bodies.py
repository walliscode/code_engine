"""Find and read the bodies of functions in a generated source file.

The engine writes each body as an empty `{` `}` pair. People or AI fill the
body in later, and regeneration must keep that code. A body is matched by its
key: `Class::name(types)` for members, or `name(types)` for free functions.
Types are taken with their parameter names and all whitespace removed, so
renaming a parameter keeps the body, but changing a type does not. A body
with a trailing qualifier such as `const` gets that qualifier in its key, so
it never matches a generated declaration and is reported rather than lost.

libclang is used only for tokenizing. Tokens don't depend on the code
compiling, so this works even though the generated code isn't self-contained.
Only function definitions at file or namespace scope are read. Anything inside
another block, such as a lambda or a class, is skipped.
"""

import clang.cindex as ci

_QUALIFIERS = ("const", "volatile", "noexcept", "override", "final")
_PARAM_SEPARATORS = ("<", "(", "[")
_PARAM_CLOSERS = (">", ")", "]")


def body_key(class_name: str | None, name: str, param_types: list[str]) -> str:
    types = ",".join(_squash(t) for t in param_types)
    prefix = f"{class_name}::" if class_name else ""
    return f"{prefix}{name}({types})"


def key_name(key: str) -> str:
    """The key without its parameter list, e.g. `SensorReader::read` for `SensorReader::read(std::uint32_t)`."""
    return key.split("(", 1)[0]


def read_bodies(source: bytes) -> dict[str, list[str]]:
    """Map each function's body key to its body texts, in the order they appear.

    The text is what sits between the braces, with CRLF line endings normalised to LF.
    """
    tu = ci.Index.create().parse("body.cpp", args=["-x", "c++", "-fsyntax-only"], unsaved_files=[("body.cpp", source)])
    tokens = [t for t in tu.get_tokens(extent=tu.cursor.extent) if t.kind != ci.TokenKind.COMMENT]
    bodies: dict[str, list[str]] = {}
    index = 0
    while index < len(tokens):
        if not _is(tokens[index], "{"):
            index += 1
            continue
        if _opens_namespace(tokens, index):
            index += 1
            continue
        close = _matching_close(tokens, index)
        if close is None:
            break
        key = _definition_key(tokens, index)
        if key is not None:
            text = source[tokens[index].extent.end.offset : tokens[close].extent.start.offset]
            bodies.setdefault(key, []).append(text.decode("utf-8").replace("\r\n", "\n"))
        index = close + 1
    return bodies


def is_empty(body: str) -> bool:
    return body.strip() == ""


def chosen_body(texts: list[str]) -> str:
    """The body to keep for a key: its first non-empty text, or "" if every text is empty."""
    return next((t for t in texts if not is_empty(t)), "")


def has_conflict(texts: list[str]) -> bool:
    """True when a key has more than one body with code in it, so the engine can't tell which to keep."""
    return sum(not is_empty(t) for t in texts) > 1


def _definition_key(tokens: list, open_brace: int) -> str | None:
    qualifiers: list[str] = []
    i = open_brace - 1
    while i >= 0 and tokens[i].kind in (_KEYWORD, _IDENTIFIER) and tokens[i].spelling in _QUALIFIERS:
        qualifiers.insert(0, tokens[i].spelling)
        i -= 1
    if i < 0 or not _is(tokens[i], ")"):
        return None
    key = _signature_key(tokens, i)
    if key is None:
        return None
    return " ".join([key, *qualifiers]) if qualifiers else key


def _signature_key(tokens: list, close_paren: int) -> str | None:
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
    if open_paren < 1 or tokens[open_paren - 1].kind != _IDENTIFIER:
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
        if _is_one_of(token, _PARAM_SEPARATORS):
            depth += 1
        elif _is_one_of(token, _PARAM_CLOSERS):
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


def _opens_namespace(tokens: list, open_brace: int) -> bool:
    for i in range(open_brace - 1, -1, -1):
        if _is_one_of(tokens[i], (";", "{", "}")):
            return False
        if tokens[i].kind == _KEYWORD and tokens[i].spelling == "namespace":
            return True
    return False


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


def _is_one_of(token, spellings: tuple[str, ...]) -> bool:
    return token.kind == _PUNCTUATION and token.spelling in spellings


def _squash(text: str) -> str:
    return "".join(text.split())


_PUNCTUATION = ci.TokenKind.PUNCTUATION
_IDENTIFIER = ci.TokenKind.IDENTIFIER
_KEYWORD = ci.TokenKind.KEYWORD
