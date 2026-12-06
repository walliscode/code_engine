import argparse
import sys
from pathlib import Path

import yaml

from code_engine.config import find_repo_root, load_project_config
from code_engine.errors import SettingsError
from code_engine.render import render_feature
from code_engine.spec import load_spec
from code_engine.validate import validate_spec


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="code_engine")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="generate skeletons from a spec")
    generate.add_argument("spec", type=Path)
    generate.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        config = load_project_config(find_repo_root(Path.cwd()))
    except SettingsError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1

    try:
        spec = load_spec(args.spec)
    except yaml.YAMLError as error:
        print(f"code_engine: {args.spec}: not valid YAML: {error}", file=sys.stderr)
        return 1
    errors = validate_spec(spec)
    if errors:
        for message in errors:
            print(f"code_engine: {args.spec}: {message}", file=sys.stderr)
        return 1
    try:
        outputs = render_feature(spec, config)
    except SettingsError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (args.out / name).write_text(content)
    return 0
