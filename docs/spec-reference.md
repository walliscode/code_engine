# Spec and config reference

How to write a spec for `code_engine`, and how to set project defaults. Specs live in `docs/specs/<feature>.yaml`, one per branch. Each spec writes into a library (see [Libraries](#libraries-planned)).

## Running the engine

From inside the repo:

```
code_engine generate docs/specs/<feature>.yaml
```

The spec's `library` block sets where the files go: `<repo root>/<parent>/<name>/`. `parent` is relative to the repo root, which is the same base `code_engine.yaml` is read from.

The engine lists every file it would create or overwrite, then asks about each one: `Apply create sensor_reader.hpp? [y/N]` for a new file, or `Apply overwrite sensor_reader.hpp? [y/N]` for an existing one. Only `y` writes the file. Anything else, including an empty answer, skips it. Files whose content is already correct are listed as unchanged and not asked about.

The engine finds `code_engine.yaml` by walking up from the current directory to the nearest `.git`. If there isn't one, it uses the current directory.

Running the same spec produces byte-identical files, written as UTF-8.

## Encoding

Spec and config files must be UTF-8. The engine reads the file's raw bytes and decodes them as UTF-8 itself, rather than using your system's default encoding, so the same file produces the same output on every machine. A file that isn't valid UTF-8 fails with its path and exit code 1. Generated files are always written as UTF-8.

## Spec fields

```yaml
library:                        # required: where the files go
  name: sensor_reader           # required: the library directory name
  parent: src                   # required: relative to the repo root
namespace: engine::sensors      # required: wraps every generated declaration
doc_style: qt                   # optional: overrides the project doc style
banner:                         # optional: overrides the project banner
  enabled: true
  char: "/"
  width: 40
files:                          # required: one entry per generated header/source pair
  - name: sensor_reader         # required: output is sensor_reader.hpp and sensor_reader.cpp
    doc: Sensor reader API.     # optional: becomes @brief in the file block
    classes:
      - name: SensorReader      # required
        doc: Reads samples.     # optional: becomes @brief on the class
        members:
          - name: read          # required
            returns: Sample     # required
            doc: Blocks and returns one sample.   # optional: becomes @brief
            return_doc: The sample read.          # optional: becomes @return
            params:
              - {name: timeout_ms, type: "std::uint32_t", doc: "Maximum wait in ms."}  # doc optional: becomes @param
```

Every field marked optional can be left out. Unknown fields, missing required fields, and duplicate names fail the run. Every problem is reported in one run, with its location, for example `files[0].classes[0].members[0].params[0].type`, and nothing is written.

Notes:

- Only `name` is required for files and classes, and `name` and `returns` for members. `classes` and `members` may be left out.
- Class names must be unique across the whole spec, not just within one file.
- Member names must be unique within a class, so C++ overloads (two members with the same name) are not yet supported.
- Class and free function names share one namespace and must be unique across the whole spec. A free function cannot have the same name as a class.

### What each field produces

| Spec field | Output |
| --- | --- |
| `files[].name` | `<name>.hpp` and `<name>.cpp` |
| `files[].doc` | `@brief` in the file block |
| `classes[].doc` | `@brief` above the class |
| `functions[]` | a free function: declared in the header, defined in the source, inside the namespace |
| `functions[].doc`, `return_doc`, `params[].doc` | the same Doxygen tags as members |
| `standard` | validated against `c++11`, `c++14`, `c++17`, `c++20`, `c++23`; default `c++17` |
| `members[].doc` | `@brief` above the member |
| `members[].return_doc` | `@return` above the member |
| `params[].doc` | `@param <name>` above the member |
| `banner` | a line above and below the file block (see below) |
| `role` | no output in the file. Sets whether the file is public or private in the library's CMake target (planned) |

The file block names the file with `@file`, for example `@file sensor_reader.hpp`.

### Not built yet

- The effect of `standard` on the CMake target: ticket #10. The field is validated now, and defaults to `c++17`.
- `fill_from`, which fills a class from an existing header: ticket #16.
- The library `mode`, the CMake output that uses roles, and install rules. Placement under `library` and file roles are built.

## Libraries (planned)

A spec writes into a **library**: a directory with one CMake target. The spec names the library and where it lives, and each file's `name` is its path relative to the library directory. Subdirectories come from the paths.

```yaml
library:
  name: sensors                  # required: the library directory and CMake target name
  parent: src/                   # required: library directory is src/sensors/
  mode: create                   # required: create | update | extend | delete
  cmake:                         # optional: overrides code_engine.yaml for this library
    minimum_version: "3.23"
files:
  - name: include/sensor_reader   # written as src/sensors/include/sensor_reader.hpp
    role: public                 # public | private
    classes: []
  - name: sensor_reader         # written as src/sensors/sensor_reader.cpp
    role: private
remove:                          # optional: library-relative paths to delete
  - old_reader.cpp
```

Rules:

- A file's `role` defaults to `public` under `include/` and `private` everywhere else in the library. Set it explicitly to override.
- `public` files are the library's interface. `private` files are its implementation. The CMake output reflects this (planned).
- `mode` says what the run may change (see below). Every run asks before each change, unless `--force` is passed.
- A library name or file path that two libraries in the project would both use is a duplicate, and generation refuses.
- Sources and headers are sorted by path in the CMake output.

### Modes

| Mode | Does | Refuses when |
| --- | --- | --- |
| `create` | writes a new library, including `CMakeLists.txt` | the library directory already exists |
| `update` | overwrites the files the spec lists | the library doesn't exist |
| `extend` | adds the files the spec lists, and adds them to the existing `target_sources` list | the library doesn't exist, or a listed file already exists |
| `delete` | removes the files the spec lists, and drops them from `CMakeLists.txt` | the library doesn't exist |

A refused run writes nothing and says which condition failed. No mode touches files the spec doesn't name, except `create`, which writes the whole library. `create` and `update` regenerate `CMakeLists.txt` in full. `extend` and `delete` edit its existing list and leave the rest of the file unchanged.

### CMake output (planned)

The default output lists sources with `target_sources` and installs headers with `FILE_SET HEADERS`, which needs CMake 3.23 or newer. `standard` is applied with `CXX_STANDARD` on the target only, so consumers are not forced to the same standard. Set `minimum_version` lower to target an older CMake, which changes the output form. The default `minimum_version` is `3.23`.

## Project config: `code_engine.yaml`

Put this at the repo root. Every key is optional.

```yaml
doc_style: triple_slash
banner:
  enabled: true
  char: "/"
  width: 48
cmake:                           # planned: project default for library CMake output
  minimum_version: "3.23"
templates:
  header.hpp.j2: templates/my_header.hpp.j2
```

Paths under `templates` are relative to the repo root. A missing path, malformed YAML, or a non-mapping file stops the run with exit code 1.

## Settings precedence

For `doc_style` and each banner setting, the first value found wins:

1. the spec
2. `code_engine.yaml`
3. the engine default

For example, a spec that sets only `banner.width` keeps the project's `banner.enabled` and `banner.char`.

## Function bodies

Each member and free function gets an empty body in its `.cpp`:

```cpp
Sample SensorReader::read(std::uint32_t timeout_ms) {
}
```

Write the code between the braces. On the next `generate`, the engine keeps it. A body is matched to its function by the class, the name, and the parameter types, so renaming a parameter keeps the body, and changing a type does not.

If a body has code but no declaration in the spec matches it, `generate` stops, lists the orphaned body, and writes nothing. Move the code or remove it, then regenerate. Empty orphaned bodies are removed silently.

Other rules:

- Only function definitions at file or namespace scope are kept. Code in a lambda, a class, or any other block in the `.cpp` is not, so keep only generated declarations and bodies in each `.cpp`.
- A body with a trailing qualifier such as `const` or `noexcept` is reported as an orphan, because the spec cannot express qualifiers yet.
- If two bodies with code have the same key, generation stops and asks you to keep one.
- CRLF line endings in a kept body are written as LF.

## Doc styles

| Name | Output |
| --- | --- |
| `javadoc` (default) | `/** ... */` with ` * ` on each line |
| `qt` | `/*! ... */` with ` * ` on each line |
| `triple_slash` | `/// ...` on each line |
| `bang` | `//! ...` on each line |

All four use the same tags. An unknown name stops the run with exit code 1 and lists the valid names.

## Banner

When enabled, a line of `char` repeated `width` times appears above and below the file block.

- The banner is off by default.
- `char` must be `/`. Any other value stops the run with exit code 1, because other characters would not form a valid C++ comment.
- `width` must be an integer of at least 3.
