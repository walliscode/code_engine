# code_engine

`code_engine` turns an agreed YAML spec into C++ header and source skeletons, with Doxygen comments and (planned) a CMake library. The spec is the contract: the engine writes declarations and empty body regions, and people or AI fill in the bodies. Each spec writes into a library, a directory with one CMake target, and several specs can merge into the same library.

## Status

Built so far:

- `generate`: writes a header and source per file in the spec
- Strict spec validation, with every error reported with its location
- Namespaces, free functions, and the C++ `standard` field
- Function bodies: empty `{ }` in the `.cpp`, kept across regeneration, and refused if orphaned
- Doxygen comments in four styles, set per spec or per project
- File header block with an optional banner
- Project config (`code_engine.yaml`) with template overrides
- Byte-identical output across runs, written as UTF-8

Planned, tracked as issues: the library model and CMake output, with `standard` applied via `CXX_STANDARD` (#10); the change preview and confirmation flow (#11–#14); `check` (#15); `fill` from existing headers (#16); references to existing code (#17); C++ overloads (#27).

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

This writes `src/sensor_reader/sensor_reader.hpp` and `src/sensor_reader/sensor_reader.cpp`. Run `.venv/bin/python -m code_engine --help` for the full command reference, or see the man page in `docs/man/`.

## Documentation

- [Spec and config reference](docs/spec-reference.md): every spec field, config key, doc style, and the banner
- [Architecture](docs/architecture.md): how a run flows through the engine, and where to change what
- [Contributing](docs/contributing.md): setup, tests, golden files, and the branch and PR rules
- [CONTEXT.md](CONTEXT.md): the domain glossary
- [docs/adr](docs/adr): the design decisions, and why they were made
