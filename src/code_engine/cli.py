"""Command-line entry point: `code_engine generate <spec>`.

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
from code_engine.mode import mode_errors
from code_engine.preview import Change, confirm, plan_changes
from code_engine.cmake_extend import extend_cmake
from code_engine.delete_mode import plan_delete, plan_delete_library
from code_engine.render import CMAKE_FILE, output_paths, render_feature
from code_engine.spec import load_spec
from code_engine.validate import validate_spec


def _report(messages: list[str]) -> int:
    """Print every message to stderr and return exit code 1."""
    for message in messages:
        print(f"code_engine: {message}", file=sys.stderr)
    return 1


def _apply(changes: list[Change], library_dir: Path, force: bool = False, signature_change: bool = False) -> int:
    """Print the preview, then confirm and apply each change on its own.

    The preview shows every body a run would delete before any prompt. `force` applies every change without
    asking. `signature_change` applies, without asking, the header and source of each file whose bodies it deletes.
    """
    for change in changes:
        print(f"{change.action:9} {change.name}")
    for change in changes:
        for key, body in change.removed_bodies:
            print(f"  body to delete: {key}")
            for line in body.strip("\n").splitlines():
                print(f"  {line}")
    signature_names = {
        name
        for change in changes
        if change.removed_bodies
        for name in (change.name, f"{change.name[:-len('.cpp')]}.hpp", f"include/{change.name[:-len('.cpp')]}.hpp")
    }
    for change in changes:
        if change.action == "unchanged":
            continue
        approved = force or (signature_change and change.name in signature_names)
        if approved or confirm(change, sys.stdin, sys.stdout):
            _write(change, library_dir)
        else:
            print(f"skipped   {change.name}")
    return 0


def _write(change: Change, library_dir: Path) -> None:
    target = library_dir / change.name
    if change.action == "delete":
        target.unlink()
    elif change.action == "rmdir":
        if any(target.iterdir()):
            print(f"kept      {change.name}")
        else:
            target.rmdir()
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(change.content)


def main(argv: list[str]) -> int:
    """Run the CLI with the given arguments (without the program name) and return the exit code."""
    parser = argparse.ArgumentParser(
        prog="code_engine",
        description="Generate C++ header and source skeletons from a YAML spec.",
        epilog=(
            "Examples:\n"
            "  code_engine generate docs/specs/sensor_reader.yaml\n\n"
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
            "Validate a spec and write its header and source skeletons into its library directory. "
            "Errors are printed with their location and nothing is written."
        ),
        epilog="Project defaults come from code_engine.yaml at the repo root; the spec's own settings override them.",
    )
    generate.add_argument("spec", type=Path, help="path to the spec file, e.g. docs/specs/feature.yaml")
    generate.add_argument("--force", action="store_true", help="apply every change without prompting")
    generate.add_argument(
        "--signature-change",
        action="store_true",
        help="delete bodies whose signature changed, and write that file's header and source, without prompting",
    )
    args = parser.parse_args(argv)

    root = find_repo_root(Path.cwd())
    config, errors = load_project_config(root)
    raw = args.spec.read_bytes()
    try:
        spec = load_spec(raw)
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        return _report([*errors, f"{args.spec}: not valid YAML: {error}"])
    errors += [f"{args.spec}: {message}" for message in validate_spec(spec)]
    if errors:
        return _report(errors)
    library_dir = root / spec["library"]["parent"] / spec["library"]["name"]
    errors += mode_errors(
        spec.get("mode", "create"),
        library_dir,
        str(library_dir.relative_to(root)),
        args.spec,
        output_paths(spec),
    )
    if errors:
        return _report(errors)

    if spec.get("mode") == "delete":
        changes, problems = plan_delete(spec, library_dir)
        if problems:
            return _report(problems)
        return _apply(changes, library_dir, force=args.force)
    if spec.get("mode") == "delete-library":
        return _apply(plan_delete_library(library_dir), library_dir, force=args.force)

    existing = {
        f"{file['name']}.cpp": read_bodies((library_dir / f"{file['name']}.cpp").read_bytes())
        for file in spec["files"]
        if (library_dir / f"{file['name']}.cpp").exists()
    }
    try:
        outputs, problems, removed = render_feature(spec, config, existing)
    except SettingsError as error:
        print(f"code_engine: {error}", file=sys.stderr)
        return 1
    if problems:
        return _report(problems)
    if spec.get("mode") == "extend":
        outputs[CMAKE_FILE], problems = extend_cmake(spec, (library_dir / CMAKE_FILE).read_text(encoding="utf-8"))
        if problems:
            return _report(problems)

    changes = plan_changes(library_dir, outputs, removed)
    return _apply(changes, library_dir, force=args.force, signature_change=args.signature_change)
