import argparse
import sys
from pathlib import Path

from code_engine.config import ConfigError, find_repo_root, load_project_config
from code_engine.docstyle import DocStyleError
from code_engine.render import render_feature
from code_engine.spec import load_spec


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="code_engine")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="generate skeletons from a spec")
    generate.add_argument("spec", type=Path)
    generate.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        config = load_project_config(find_repo_root(Path.cwd()))
    except ConfigError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1

    spec = load_spec(args.spec)
    try:
        outputs = render_feature(spec, config)
    except DocStyleError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (args.out / name).write_text(content)
    return 0
