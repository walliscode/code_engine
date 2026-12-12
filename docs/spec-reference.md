# Spec and config reference

How to write a spec for `code_engine`, and how to set project defaults. A spec is any YAML file you pass to the engine. Each spec writes into a library (see [Libraries](#libraries)).

Some parts of this page describe behaviour that is planned but not built yet. Each one is marked **(planned)**, and the [status table](#status) lists what is built.

## Running the engine

From inside the repo:

```
code_engine generate <spec>.yaml
```

Every path resolves from the repo root: the nearest folder containing `.git`. That covers the spec path you pass, the library `parent`, and `code_engine.yaml`. It does not depend on the directory you run the command from. (The spec path is read from the current directory today; resolving it from the repo root is planned.)

The spec's `library` block sets where the files go: `<repo root>/<parent>/<name>/`.

The engine lists every file it would create or overwrite, then asks about each one: `Apply create sensor_reader.hpp? [y/N]` for a new file, or `Apply overwrite sensor_reader.hpp? [y/N]` for an existing one. Only `y` writes the file. Anything else, including an empty answer, skips it. Files whose content is already correct are listed as unchanged and not asked about. `--force` applies every change without asking.

The engine finds `code_engine.yaml` by walking up from the current directory to the nearest `.git`. If there isn't one, it uses the current directory.

Running the same spec produces byte-identical files, written as UTF-8.

## Encoding

Spec and config files must be UTF-8. The engine reads the file's raw bytes and decodes them as UTF-8 itself, rather than using your system's default encoding, so the same file produces the same output on every machine. A file that isn't valid UTF-8 fails with its path and exit code 1. Generated files are always written as UTF-8.

## Spec fields

```yaml
library:                        # required: where the files go
  name: sensors                 # required: the library directory name and CMake target
  parent: src                   # required: relative to the repo root
uses:                           # optional (planned): libraries this one links to, by name
  - legacy
mode: create                    # optional: create (default) | update | extend | delete | delete-library
namespace: engine::sensors      # required: wraps every generated declaration
doc_style: qt                   # optional: overrides the project doc style
banner:                         # optional: overrides the project banner
  enabled: true
  char: "/"
  width: 40
files:                          # required: one entry per generated header/source pair
  - name: sensor_reader         # required: a bare name, no slashes or extension
    role: public                # required: public | private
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
- A file's `name` is a bare name. Slashes are not allowed, and subfolders are not allowed.
- A file's location is never written in the spec. Its `role` decides where it goes (see [Roles and locations](#roles-and-locations)).

### What each field produces

| Spec field | Output |
| --- | --- |
| `files[].name` | a header and a source, named `<name>.hpp` and `<name>.cpp` |
| `files[].role` | where the header and source go: see [Roles and locations](#roles-and-locations) |
| `files[].doc` | `@brief` in the file block |
| `classes[].doc` | `@brief` above the class |
| `functions[]` | a free function: declared in the header, defined in the source, inside the namespace |
| `functions[].doc`, `return_doc`, `params[].doc` | the same Doxygen tags as members |
| `standard` | validated against `c++11`, `c++14`, `c++17`, `c++20`, `c++23`; default `c++17` |
| `members[].doc` | `@brief` above the member |
| `members[].return_doc` | `@return` above the member |
| `params[].doc` | `@param <name>` above the member |
| `banner` | a line above and below the file block (see below) |

The file block names the file with `@file`, for example `@file sensor_reader.hpp`. It does not show the role.

## Status

| Feature | Status |
| --- | --- |
| `library` with `name` and `parent`, output under `<repo root>/<parent>/<name>/` | built |
| Bare file names, and `role` decides location (`public` in `include/`, otherwise at the root) | built |
| `role` required, `public` or `private` | built |
| `mode`: `create` (default) and `update` | built (#37) |
| `mode`: `create` (default), `update`, `extend` | built (#37, #38) |
| `mode`: `delete` | built (#37, #40) |
| `mode`: `delete-library` | built |
| `uses`: libraries this one links to | planned (#44) |
| `CMakeLists.txt` with `FILE_SET library_public_headers`, `library_private_headers` and `SOURCES` | built (#35) |
| `fill_from`, which fills a class from an existing header | planned (#45) |
| `--force`, the change preview with removals and additions | built (#41, #42) |
| `--signature-change`, which deletes bodies whose signature changed | built (#42) |
| `check` | planned (#43) |
| The effect of `standard` on the CMake target | built (#35) |

Until the planned features are built, the engine rejects `uses` as an unknown field.

## Libraries

A spec writes into a **library**: a directory with one CMake target. The spec names the library and its parent. The library directory is `<repo root>/<parent>/<name>/`.

Inside a library:

- A **public** file's header goes in `include/`. Its source goes at the library root.
- A **private** file's header and source both go at the library root.
- No subfolders beyond `include/`.

A library exists when its `CMakeLists.txt` exists. `create` (the default) is refused when that file exists, and the refusal names the library and says to use `mode: update`. `update`, `extend`, `delete`, and `delete-library` are refused when that file is missing. A directory without a `CMakeLists.txt` is not a library. `extend` is also refused when a file it would add already exists, and the refusal names the path. A refused run writes nothing. An `extend` writes only the files its spec lists. It edits the existing `CMakeLists.txt` in place. Each new entry goes into its matching file set, and each set's entries stay sorted. A set that is missing is added in the template's layout. Every other line, including hand-written ones, is kept as it is.

### Roles and locations

Each file produces a header and a source. Its `role` decides where they go:

| Role | Header | Source |
| --- | --- | --- |
| `public` | `<library>/include/<name>.hpp` | `<library>/<name>.cpp` |
| `private` | `<library>/<name>.hpp` | `<library>/<name>.cpp` |

A public header is included from its source by its bare name, for example `#include "sensor_reader.hpp"`. The CMake output adds the `include/` folder to the target's include path so this works.

### Modes

| Mode | Does | Refuses when |
| --- | --- | --- |
| `create` | writes a new library, including `CMakeLists.txt` | the library's `CMakeLists.txt` already exists |
| `update` | overwrites the files the spec lists | the library's `CMakeLists.txt` is missing |
| `extend` | adds the files the spec lists, and adds them to the existing `target_sources` file sets | the library's `CMakeLists.txt` is missing, a listed file already exists, the file has no `target_sources` block, or the spec's `standard` differs from the file's `CXX_STANDARD` |
| `delete` | removes the files the spec lists, and drops them from `CMakeLists.txt` | the library doesn't exist |
| `delete-library` | removes the whole library directory, including hand-written files the spec doesn't name | the library doesn't exist |

A listed file that is not on disk is shown as `unchanged`. A refused run writes nothing and says which condition failed. No mode touches files the spec doesn't name, except `create`, which writes the whole library, and `delete-library`, which removes it. `create` and `update` regenerate `CMakeLists.txt` in full. `extend` and `delete` edit its existing file sets and leave the rest of the file unchanged.

A `delete` spec needs `library` and `files`. A `delete-library` spec needs only `library`. Neither needs `namespace`, since neither generates code.

Every run shows a preview and asks before each change, unless `--force` is passed.

### Dependencies

`uses` lists the libraries this one links to, by name. The engine checks that each named library exists in the project and fails if one doesn't. The CMake output links them with `target_link_libraries`. Headers are never named in a spec: consumers get a library's public headers through the link.

### CMake output

The library's `CMakeLists.txt` declares public headers with `FILE_SET library_public_headers` (base `include/`), private headers with `FILE_SET library_private_headers`, and sources with `FILE_SET SOURCES`, all through `target_sources` on the same target, sorted by path. CMake rejects nested file-set base directories, so the private headers use their own set. `FILE_SET SOURCES` needs CMake 4.4 or newer. The generated file does not declare that minimum, since project-level CMake is out of scope for now. `standard`, when set, is applied with `CXX_STANDARD` on the target only, so consumers are not forced to the same standard. When it is not set, no standard is written. The file has no `cmake_minimum_required` or `project()`.

Install rules (`cmake --install`) are not part of this version.

## Project config: `code_engine.yaml`

Put this at the repo root. Every key is optional.

```yaml
doc_style: triple_slash
banner:
  enabled: true
  char: "/"
  width: 48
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

**Signature changes.** When a declaration keeps its class and name but changes its parameter types, its old body is orphaned under its old key. If the spec still declares a function with that class and name, the body is a signature change rather than a stop:

- Normal mode lists the body under the file's `overwrite` item, with the key and the code, before any prompt. Answering `y` deletes it along with the rest of the file's changes. Answering anything else keeps the file as it was.
- `--signature-change` deletes such bodies without asking. It also writes that file's header and source without asking, so the header and source agree. Other files still prompt.
- `--force` applies every change without asking, including these deletions.

An orphan whose class and name match no declaration still stops generation, even with `--signature-change`.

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
