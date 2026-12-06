import argparse
from pathlib import Path

from code_engine.render import render_feature
from code_engine.spec import load_spec


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="code_engine")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="generate skeletons from a spec")
    generate.add_argument("spec", type=Path)
    generate.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, content in render_feature(spec).items():
        (args.out / name).write_text(content)
    return 0
