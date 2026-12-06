# Spec and config reference

How to write a spec for `code_engine`, and how to set project defaults. Specs live in `docs/specs/<feature>.yaml`, one per feature or branch.

## Running the engine

From inside the repo:

```
code_engine generate docs/specs/<feature>.yaml --out <output-dir>
```

The engine lists every file it would create or overwrite, then asks about each one: `Apply create sensor_reader.hpp? [y/N]` for a new file, or `Apply overwrite sensor_reader.hpp? [y/N]` for an existing one. Only `y` writes the file. Anything else, including an empty answer, skips it. Files whose content is already correct are listed as unchanged and not asked about.

The engine finds `code_engine.yaml` by walking up from the current directory to the nearest `.git`. If there isn't one, it uses the current directory.

Running the same spec produces byte-identical files, written as UTF-8.

## Encoding

Spec and config files must be UTF-8. The engine reads the file's raw bytes and decodes them as UTF-8 itself, rather than using your system's default encoding, so the same file produces the same output on every machine. A file that isn't valid UTF-8 fails with its path and exit code 1. Generated files are always written as UTF-8.

## Spec fields

```yaml
feature: sensor_reader          # required: names the feature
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

The file block names the file with `@file`, for example `@file sensor_reader.hpp`.

### Not built yet

- The effect of `standard` on the CMake target: ticket #10. The field is validated now, and defaults to `c++17`.
- `fill_from`, which fills a class from an existing header: ticket #16.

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
