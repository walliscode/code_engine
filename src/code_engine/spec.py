from pathlib import Path

import yaml


def load_spec(path: Path) -> dict:
    return yaml.safe_load(path.read_text())
