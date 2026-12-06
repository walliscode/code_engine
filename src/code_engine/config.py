"""Project configuration from `code_engine.yaml` at the repo root.

All keys are optional. Problems are returned as messages rather than raised,
so they can be reported together with spec errors.
"""

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from code_engine.docstyle import STYLES, unknown_style_message
from code_engine.spec import load_spec
from code_engine.validate import banner_errors

CONFIG_FILE = "code_engine.yaml"
CONFIG_KEYS = {"doc_style", "banner", "templates"}


@dataclass
class ProjectConfig:
    doc_style: str | None = None
    template_overrides: dict[str, Path] = field(default_factory=dict)
    banner: dict = field(default_factory=dict)


def find_repo_root(start: Path) -> Path:
    """Return the nearest directory at or above `start` that contains `.git`, or `start` if none does."""
    for candidate in [start, *start.parents]:
        if (candidate / ".git").exists():
            return candidate
    return start


def load_project_config(root: Path) -> tuple[ProjectConfig, list[str]]:
    """Load `code_engine.yaml` from `root`.

    Returns the config and a list of error messages. A missing file gives
    defaults and no errors. Template override paths are resolved against `root`.
    """
    path = root / CONFIG_FILE
    if not path.exists():
        return ProjectConfig(), []
    try:
        data = load_spec(path.read_bytes()) or {}
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        return ProjectConfig(), [f"{CONFIG_FILE}: not valid YAML: {error}"]
    if not isinstance(data, dict):
        return ProjectConfig(), [f"{CONFIG_FILE}: expected a mapping"]

    errors = [f"{CONFIG_FILE}: {key}: unknown field" for key in data if key not in CONFIG_KEYS]
    doc_style = data.get("doc_style")
    if doc_style is not None and doc_style not in STYLES:
        errors.append(unknown_style_message(f"{CONFIG_FILE}: doc_style", doc_style))
    banner = data.get("banner") or {}
    errors += banner_errors(banner, f"{CONFIG_FILE}: banner")

    templates = data.get("templates") or {}
    if not isinstance(templates, dict):
        return ProjectConfig(doc_style=doc_style, banner=banner), errors + [f"{CONFIG_FILE}: templates: expected a mapping"]
    overrides = {}
    for name, rel in templates.items():
        target = root / str(rel)
        if target.is_file():
            overrides[name] = target
        else:
            errors.append(f"{CONFIG_FILE}: template override for {name} not found: {rel}")
    return ProjectConfig(doc_style=doc_style, template_overrides=overrides, banner=banner), errors
