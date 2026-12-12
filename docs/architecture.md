# Architecture

This page explains how a run moves through the engine, and which module owns which step. For the decisions behind it, see [docs/adr](adr).

## The pipeline

A `generate` run does five things, in order. Nothing is written until the last step.

```mermaid
flowchart TD
    A[code_engine generate spec] --> B[Load project config]
    A --> C[Read spec bytes]
    B --> D[Collect config errors]
    C --> E[Decode UTF-8 and parse YAML]
    E --> F[Validate schema]
    A --> K[Read bodies from existing .cpp files]
    D --> G{Any errors?}
    F --> X[Check mode against whether the library exists]
    X --> G
    G -- Yes --> H[Print every error with location, exit 1]
    G -- No --> I[Render header and source in memory, keeping bodies]
    K --> I
    I --> L{Orphaned bodies?}
    L -- Yes --> H
    L -- Signature change --> M[Preview the body to delete, confirm or apply with a flag]
    M --> J
    L -- No --> J[Write files as UTF-8]
```

1. **Config.** `code_engine.yaml` is found at the repo root (the nearest `.git`). Its problems are collected, not raised. Every path in a run, including the spec path and the library `parent`, resolves from that root.
2. **Spec.** The file is read once as bytes, decoded as UTF-8, and parsed as YAML.
3. **Validate.** The parsed data is checked against the schema. Every problem is collected, with its location.
4. **Mode.** `create` refuses a library whose `CMakeLists.txt` exists, and `update`, `extend`, `delete`, and `delete-library` require one. `extend` also refuses a file it would add that already exists. A refused run reports the library and writes nothing. For `extend`, the existing `CMakeLists.txt` is edited in place, so its hand-written lines are kept.
5. **Bodies.** Existing `.cpp` files are read for their function bodies, so the code people wrote is kept.
6. **Preview and write.** Text is built in memory. A body with no matching declaration stops the run. Each file is then listed as create, overwrite, or unchanged, and each change is confirmed before it is written, as UTF-8. Declined files are left alone.

Because errors from config and spec are gathered before anything is rendered, one run reports every problem.

## Modules

| Module | Responsibility |
| --- | --- |
| `cli.py` | Argument parsing, the steps above, and exit codes |
| `config.py` | Reads `code_engine.yaml` and returns settings plus errors |
| `spec.py` | Turns raw spec bytes into a dict |
| `cmake_extend.py` | Adds a spec's files to an existing `CMakeLists.txt` in place, keeping lines the engine did not write |
| `mode.py` | Checks each mode's preconditions against the library's `CMakeLists.txt` before any write |
| `validate.py` | Schema rules: required and unknown fields, duplicates, style and banner values |
| `bodies.py` | Reads existing function bodies from a `.cpp`, using libclang's tokenizer |
| `preview.py` | Plans each file as create, overwrite, or unchanged, carries the bodies a run would delete, and confirms each change |
| `render.py` | Builds the template context, fills in kept bodies, separates signature-change removals from orphans, and renders `CMakeLists.txt` |
| `docstyle.py` | Comment delimiters for the four Doxygen styles, and style resolution |
| `errors.py` | `SettingsError`, the base for problems found at render time |
| `templates/` | Jinja2 templates for the header and source files |

## Where to change what

- **A new spec field:** add it to the schema in `validate.py`, use it in `render.py`, and document it in `docs/spec-reference.md`. Add a validation test and a golden test.
- **A new Doxygen style:** add it to `STYLES` in `docstyle.py`. Its tags stay the same, so only the delimiters are new.
- **A different file layout:** edit the templates in `templates/`. Projects can override a template without changing the engine, through `templates` in `code_engine.yaml`.
- **A new error:** collect it as a message with a location. Don't raise. The CLI prints every message in one run.

## Rules that shape the code

- **Paths resolve from the repo root.** The spec path, the library `parent`, and `code_engine.yaml` all resolve from the nearest `.git`, never from the current directory. (The spec path is still read from the current directory until that change is built.)
- **A file's role decides its location** (#34). Public headers go in `include/`, and everything else sits at the library root. Specs never write locations.
- **Rendering is pure.** `render.py` returns strings and never touches the output directory, so a failed run leaves nothing half-written.
- **The engine never writes function bodies** (ADR 0002). It writes an empty `{ }`, and keeps whatever people or AI put there.
- **The spec owns declarations** (ADR 0003). Regeneration overwrites them, so hand edits to declarations are not preserved.
- **Output is deterministic.** The same spec gives the same bytes, which is what makes golden-file tests possible.

## Planned work

Planned work, tracked as issues in #3:

- **Dependencies** (#44): a spec's `uses` list, checked against the project and linked in CMake.
- **`check`** (#43) will reuse the same pipeline: render in memory, then compare with the files on disk, without writing.
- **`fill`** (#45) will add a libclang-based reader (ADR 0004) that runs in the opposite direction, from headers to spec.
