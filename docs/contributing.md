# Contributing

This page covers setup, the checks every change must pass, how golden files work, and how work flows through branches and issues.

## Setup

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Checks

Run all three before committing:

```
.venv/bin/pytest           # full test suite
.venv/bin/mypy src         # typecheck
.venv/bin/python -m pyflakes src tests   # lint
```

Run a single file while working, for example `.venv/bin/pytest tests/test_validation.py`.

## Tests

Most tests run the real CLI in a subprocess, on small specs, and check the files it writes, the exit code, and the messages it prints. Tests don't reach into private helpers.

- `tests/fixtures/` holds the input specs, and `expected/` beside each one holds the golden output.
- A golden test fails if the output differs by a single byte. Check the diff before accepting a change.

### Updating golden files

When an output change is intentional, regenerate the golden files and review the diff:

```
.venv/bin/python -m code_engine generate tests/fixtures/sensor_reader/spec.yaml
cp out/sensor_reader/* tests/fixtures/sensor_reader/expected/   # output path is <parent>/<name>/ from each fixture's library block
.venv/bin/python -m code_engine generate tests/fixtures/documented/spec.yaml
cp out/sensor_reader/* tests/fixtures/documented/expected/
rm -rf out
git diff tests/fixtures
```

Only commit the diff if every change in it is intended.

## Writing a test

Add it to the file that covers the behaviour. Follow the pattern already there:

1. Write the spec or config in `tmp_path`, or use a fixture.
2. Run `python -m code_engine generate` with `subprocess`, from the test's `tmp_path`. Pass `input="y\n"` so the engine's confirmation prompt accepts each change.
3. Assert on the exit code, the output files, or the stderr messages.

Write the test first, watch it fail, then make it pass.

## Branches and pull requests

- Work on a branch. Never commit directly to `main`.
- Open a pull request into `main`. It must include pseudocode and a Mermaid diagram for each workflow the change touches (see `AGENTS.md`).
- Link the issue with `Closes #N` in the PR body.

## Issues

Work is tracked as GitHub issues, labelled `ready-for-agent` when it can be picked up, or `needs-info` when a decision is still open. Each ticket lists what it's blocked by, so check that the blockers are closed before starting. The feature spec is issue #3.

## Design changes

Decisions go in two places:

- [CONTEXT.md](../CONTEXT.md) for terms. Keep it free of implementation detail.
- [docs/adr](adr) for decisions that are hard to reverse and came from a real trade-off. Use the next free number.

If you change a rule, update the spec reference and the architecture page in the same branch.
