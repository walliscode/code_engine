# Architecture

This page explains how a run moves through the engine, and which module owns which step. For the decisions behind it, see [docs/adr](adr).

## The pipeline

A `generate` run does four things, in order. Nothing is written until the last step.

```mermaid
flowchart TD
    A[code_engine generate spec --out dir] --> B[Load project config]
    A --> C[Read spec bytes]
    B --> D[Collect config errors]
    C --> E[Decode UTF-8 and parse YAML]
    E --> F[Validate schema]
    D --> G{Any errors?}
    F --> G
    G -- Yes --> H[Print every error with location, exit 1]
    G -- No --> I[Render header and source in memory]
    I --> J[Write files as UTF-8]
```

1. **Config.** `code_engine.yaml` is found at the repo root (the nearest `.git`). Its problems are collected, not raised.
2. **Spec.** The file is read once as bytes, decoded as UTF-8, and parsed as YAML.
3. **Validate.** The parsed data is checked against the schema. Every problem is collected, with its location.
4. **Render, then write.** Text is built in memory. Only then are files written, as UTF-8.

Because errors from config and spec are gathered before anything is rendered, one run reports every problem.

## Modules

| Module | Responsibility |
| --- | --- |
| `cli.py` | Argument parsing, the four steps above, and exit codes |
| `config.py` | Reads `code_engine.yaml` and returns settings plus errors |
| `spec.py` | Turns raw spec bytes into a dict |
| `validate.py` | Schema rules: required and unknown fields, duplicates, style and banner values |
| `render.py` | Builds the template context and renders each file |
| `docstyle.py` | Comment delimiters for the four Doxygen styles, and style resolution |
| `errors.py` | `SettingsError`, the base for problems found at render time |
| `templates/` | Jinja2 templates for the header and source files |

## Where to change what

- **A new spec field:** add it to the schema in `validate.py`, use it in `render.py`, and document it in `docs/spec-reference.md`. Add a validation test and a golden test.
- **A new Doxygen style:** add it to `STYLES` in `docstyle.py`. Its tags stay the same, so only the delimiters are new.
- **A different file layout:** edit the templates in `templates/`. Projects can override a template without changing the engine, through `templates` in `code_engine.yaml`.
- **A new error:** collect it as a message with a location. Don't raise. The CLI prints every message in one run.

## Rules that shape the code

- **Rendering is pure.** `render.py` returns strings and never touches the output directory, so a failed run leaves nothing half-written.
- **The engine never writes function bodies** (ADR 0002). Body regions are reserved for people or AI to fill in.
- **The spec owns declarations** (ADR 0003). Regeneration overwrites them, so hand edits to declarations are not preserved.
- **Output is deterministic.** The same spec gives the same bytes, which is what makes golden-file tests possible.

## Planned work

`check` (#15) will reuse the same pipeline: render in memory, then compare with the files on disk, without writing. `fill` (#16) will add a libclang-based reader (ADR 0004) that runs in the opposite direction, from headers to spec.
