import yaml


def load_spec(raw: bytes) -> dict:
    """Parse a spec from its raw file bytes.

    The bytes are decoded as UTF-8 explicitly, rather than with the system
    default encoding, so the same file parses the same way on every machine.
    Raises UnicodeDecodeError if the bytes are not valid UTF-8, and
    yaml.YAMLError if the text is not valid YAML.
    """
    return yaml.safe_load(raw.decode("utf-8"))
