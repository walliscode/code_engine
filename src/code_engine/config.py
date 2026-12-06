from dataclasses import dataclass, field
from pathlib import Path

import yaml

CONFIG_FILE = "code_engine.yaml"


class ConfigError(Exception):
    pass


@dataclass
class ProjectConfig:
    doc_style: str | None = None
    template_overrides: dict[str, Path] = field(default_factory=dict)


def load_project_config(root: Path) -> ProjectConfig:
    path = root / CONFIG_FILE
    if not path.exists():
        return ProjectConfig()
    data = yaml.safe_load(path.read_text()) or {}
    overrides = {}
    for name, rel in (data.get("templates") or {}).items():
        target = root / rel
        if not target.is_file():
            raise ConfigError(f"template override for {name} not found: {rel}")
        overrides[name] = target
    return ProjectConfig(doc_style=data.get("doc_style"), template_overrides=overrides)
