import yaml


def load_spec(raw: bytes) -> dict:
    return yaml.safe_load(raw.decode("utf-8"))
