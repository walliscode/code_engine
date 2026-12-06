import argparse
import hashlib
import sys
from pathlib import Path

import yaml

from code_engine.config import find_repo_root, load_project_config
from code_engine.errors import SettingsError
from code_engine.render import render_feature
from code_engine.spec import load_spec
from code_engine.validate import validate_spec


def _report(messages: list[str]) -> int:
    for message in messages:
        print(f"code_engine: {message}", file=sys.stderr)
    return 1


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="code_engine")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="generate skeletons from a spec")
    generate.add_argument("spec", type=Path)
    generate.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    config, errors = load_project_config(find_repo_root(Path.cwd()))
    raw = args.spec.read_bytes()
    try:
        spec = load_spec(raw)
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        return _report([*errors, f"{args.spec}: not valid YAML: {error}"])
    errors += [f"{args.spec}: {message}" for message in validate_spec(spec)]
    if errors:
        return _report(errors)

    try:
        outputs = render_feature(spec, config, hashlib.sha256(raw).hexdigest())
    except SettingsError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (args.out / name).write_bytes(content.encode("utf-8"))
    return 0
