"""Command-line entry point: `code_engine generate <spec> --out <dir>`.

Flow: load project config and spec, validate, render in memory, then write.
Nothing is written unless every check passes.
"""

import argparse
import sys
from pathlib import Path

import yaml

from code_engine.bodies import read_bodies
from code_engine.config import find_repo_root, load_project_config
from code_engine.errors import SettingsError
from code_engine.preview import confirm, plan_changes
from code_engine.render import render_feature
from code_engine.spec import load_spec
from code_engine.validate import validate_spec


def _report(messages: list[str]) -> int:
    """Print every message to stderr and return exit code 1."""
    for message in messages:
        print(f"code_engine: {message}", file=sys.stderr)
    return 1


def main(argv: list[str]) -> int:
    """Run the CLI with the given arguments (without the program name) and return the exit code."""
    parser = argparse.ArgumentParser(
        prog="code_engine",
        description="Generate C++ header and source skeletons from a YAML spec.",
        epilog=(
            "Examples:\n"
            "  code_engine generate docs/specs/sensor_reader.yaml --out src/sensors\n\n"
            "Project settings are read from code_engine.yaml at the repo root.\n"
            "See docs/spec-reference.md for the spec format."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    generate = commands.add_parser(
        "generate",
        help="generate skeletons from a spec",
        description=(
            "Validate a spec and write its header and source skeletons into --out. "
            "Errors are printed with their location and nothing is written."
        ),
        epilog="Project defaults come from code_engine.yaml at the repo root; the spec's own settings override them.",
    )
    generate.add_argument("spec", type=Path, help="path to the spec file, e.g. docs/specs/feature.yaml")
    generate.add_argument("--out", type=Path, required=True, help="directory to write the generated files into")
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

    existing = {
        f"{file['name']}.cpp": read_bodies((args.out / f"{file['name']}.cpp").read_bytes())
        for file in spec["files"]
        if (args.out / f"{file['name']}.cpp").exists()
    }
    try:
        outputs, problems = render_feature(spec, config, existing)
    except SettingsError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1
    if problems:
        return _report(problems)

    changes = plan_changes(args.out, outputs)
    for change in changes:
        print(f"{change.action:9} {change.name}")
    for change in changes:
        if change.action == "unchanged":
            continue
        if confirm(change, sys.stdin, sys.stdout):
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / change.name).write_bytes(change.content)
        else:
            print(f"skipped   {change.name}")
    return 0
