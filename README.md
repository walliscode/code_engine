# code_engine

Generates C++ header and source skeletons, with Doxygen comments and a CMake target, from a YAML spec. Engine work is in progress; see the open issues for what's built.

- Writing a spec and project config: [docs/spec-reference.md](docs/spec-reference.md)
- Design decisions: [CONTEXT.md](CONTEXT.md) and [docs/adr](docs/adr)

## Quick start

```
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
code_engine generate docs/specs/<feature>.yaml --out <output-dir>
.venv/bin/pytest
```
