from dataclasses import dataclass, field
from pathlib import Path

import yaml

CONFIG_FILE = "code_engine.yaml"


from code_engine.errors import SettingsError


class ConfigError(SettingsError):
    pass


@dataclass
class ProjectConfig:
    doc_style: str | None = None
    template_overrides: dict[str, Path] = field(default_factory=dict)
    banner: dict = field(default_factory=dict)


def find_repo_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / ".git").exists():
            return candidate
    return start


def load_project_config(root: Path) -> ProjectConfig:
    path = root / CONFIG_FILE
    if not path.exists():
        return ProjectConfig()
    try:
        data = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as error:
        raise ConfigError(f"{CONFIG_FILE} is not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise ConfigError(f"{CONFIG_FILE} must be a mapping")
    overrides = {}
    for name, rel in (data.get("templates") or {}).items():
        target = root / rel
        if not target.is_file():
            raise ConfigError(f"template override for {name} not found: {rel}")
        overrides[name] = target
    banner = data.get("banner") or {}
    if not isinstance(banner, dict):
        raise ConfigError(f"{CONFIG_FILE} banner must be a mapping")
    return ProjectConfig(doc_style=data.get("doc_style"), template_overrides=overrides, banner=banner)
