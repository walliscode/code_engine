# code_engine

`code_engine` turns an agreed YAML spec into C++ header and source skeletons, with Doxygen comments. The spec is the contract: the engine writes declarations and empty body regions, and people or AI fill in the bodies. Each spec writes into a library, a directory with one CMake target. Each file is marked public or private, and the role decides where it goes.

## Status

Built so far:

- `generate`: writes a header and source per file in the spec, into the spec's library directory
- Strict spec validation, with every error reported with its location
- Namespaces, free functions, and the C++ `standard` field
- Function bodies: empty `{ }` in the `.cpp`, kept across regeneration, and refused if orphaned
- Doxygen comments in four styles, set per spec or per project
- File header block with an optional banner
- Project config (`code_engine.yaml`) with template overrides
- Byte-identical output across runs, written as UTF-8
- Library placement: output goes to `<repo root>/<parent>/<name>/`

Planned, tracked as issues: file roles (public or private, #34); the CMake output with `FILE_SET` and `CXX_STANDARD` (#35, #36); the modes `create`, `update`, `extend`, and `delete` (#37, #38, #40); duplicate refusal (#39); the change preview and `--force` (#41, #42); `check` (#43); library dependencies (#44); `fill` from existing headers (#45). The status table in [the spec reference](docs/spec-reference.md#status) lists each feature.

The build is driven by issue #3, the feature spec.

## Install

Requires Python 3.10 or newer.

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Usage

Write a spec, for example `docs/specs/sensor_reader.yaml`:

```yaml
library:
  name: sensor_reader
  parent: src
namespace: engine::sensors
files:
  - name: sensor_reader
    role: private
    doc: Sensor reader API.
    classes:
      - name: SensorReader
        doc: Reads calibrated samples from a sensor.
        members:
          - name: read
            returns: Sample
            doc: Blocks up to timeout_ms and returns one sample.
            return_doc: The sample read from the sensor.
            params:
              - {name: timeout_ms, type: "std::uint32_t", doc: "Maximum wait in milliseconds."}
```

Generate the skeletons:

```
.venv/bin/python -m code_engine generate docs/specs/sensor_reader.yaml
```

It lists each file it would write, and asks before each create or overwrite. Type `y` to write a file.

This writes `src/sensor_reader/sensor_reader.hpp` and `src/sensor_reader/sensor_reader.cpp`. Because the file is `private`, both sit at the library root. A `public` file's header would go in `include/` instead. The `role` line is planned (#34) and the engine rejects it until that is built. Run `.venv/bin/python -m code_engine --help` for the full command reference, or see the man page in `docs/man/`.

## Documentation

- [Spec and config reference](docs/spec-reference.md): every spec field, config key, doc style, and the banner
- [Architecture](docs/architecture.md): how a run flows through the engine, and where to change what
- [Contributing](docs/contributing.md): setup, tests, golden files, and the branch and PR rules
- [CONTEXT.md](CONTEXT.md): the domain glossary
- [docs/adr](docs/adr): the design decisions, and why they were made
