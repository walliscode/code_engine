# Code Engine

A deterministic generator that turns an agreed YAML spec into C++ skeletons (headers, sources, Doxygen comments, and a CMake library target). Humans and AI agree on a spec before the engine runs; the engine never writes function bodies.

## Language

**Spec**:
A YAML file describing one small unit of work: a namespace, the files it produces, and the classes, members, and free functions in each. Any YAML file passed to the engine.
_Avoid_: Schema, contract, design doc

**Library**:
The unit a spec writes into: a directory holding one set of generated files and one CMake target. A spec names its library and the parent directory it lives under. Several specs may write into the same library.
_Avoid_: Module, package, feature

**Feature**:
The unit a spec covers, usually one per branch or commit. Names the spec file.
_Avoid_: Module, package

**Role**:
A file's visibility in its library: **public** (for consumers; its header goes in `include/`) or **private** (for the library only; its header and source sit at the library root). Set on each file in the spec.
_Avoid_: Visibility, access level

**Mode**:
The setting in a spec that says what a run may change in its library: **create** (write a new library), **update** (overwrite listed files), **extend** (add listed files), **delete** (remove listed files), or **delete-library** (remove the whole library directory, including files the spec does not name). Every run confirms its changes unless forced. Only `delete-library` touches files the spec does not name; see ADR 0008.
_Avoid_: Action, operation

**Skeleton**:
A generated header or source file containing declarations, Doxygen blocks, and empty body regions ready to fill.
_Avoid_: Stub, scaffold, template output

**Declaration**:
A class, member, or free function signature in a skeleton. The spec is its only source of truth.
_Avoid_: Signature (when referring to the whole entry)

**Body**:
The code between the braces of a generated function in a `.cpp`. The engine writes it empty, a human or AI fills it in, and regeneration keeps it, matched by the function's key.
_Avoid_: Fence, marker region, protected block

**Body key**:
The class, name, and parameter types of a function, e.g. `SensorReader::read(std::uint32_t)`. Parameter names are not part of the key.
_Avoid_: Signature id

**Orphaned body**:
A body with code whose key no longer matches any declaration in the spec. Generation refuses until it is moved or removed, unless it is a signature change (see **Signature-change mode**).

**Overwrite**:
Regeneration replacing a declaration in a skeleton with the spec's version. Declarations are never preserved from a hand edit.
_Avoid_: Sync, update

**Removal**:
Deleting a declaration or file that the spec no longer declares, or a file the spec lists in its removal list.
_Avoid_: Cleanup, prune

**Change preview**:
The list of overwrites and removals a normal-mode run would make, shown before any write.
_Avoid_: Dry run, diff

**Force mode**:
A generation mode that applies every change in the preview without asking.
_Avoid_: Yes mode, non-interactive

**Signature-change mode**:
A body whose class and name still match a declaration, but whose parameter types changed. The old body is listed in the preview and deleted only when confirmed. The `--signature-change` flag deletes it without asking, along with that file's header and source. See ADR 0009.
_Avoid_: Body reset

**Reverse generation**:
A command that fills a spec entry's members from an existing header. A class opts in with a `fill_from` field naming the header. Fill adds members found in the header that the spec lacks and leaves existing entries untouched. Declarations the parser can't handle are skipped with a warning. The output is a normal spec change, reviewed like any other.
_Avoid_: Import, reverse engineering

**Project config**:
A `code_engine.yaml` file at the repo root that sets the project-wide doc style and the template locations. Every spec draws from it unless the spec overrides a setting.
_Avoid_: Settings, global config

**Doc style**:
The comment syntax used for generated Doxygen blocks (for example `/** */`, `/*! */`, `///`, `//!`). Set once in the project config and optionally overridden per spec. The tags inside the comment are the same across styles.
_Avoid_: Comment format, theme

**Template override**:
A project-owned file that replaces one of the engine's default templates. Anything not overridden falls back to the engine's default.
_Avoid_: Custom template, fork

**Setting layers**:
Engine defaults, overridden by the project config, overridden by a spec. Applies to doc style and banner settings.
_Avoid_: Precedence, hierarchy

**Banner**:
A divider line above and below the `@file` block, built from a character repeated to a width. Both are settings with engine defaults.
_Avoid_: Divider, rule

**File header block**:
The Doxygen `@file` comment at the top of a generated file, optionally wrapped in a banner.
_Avoid_: License header, preamble

**Staleness check**:
A read-only command that regenerates skeletons in memory and fails if they differ from files on disk.
_Avoid_: Lint, verify

**Engine**:
The `code_engine` program: it validates a spec, renders templates, and writes skeletons and CMake files.
_Avoid_: Generator, tool

**Generation run**:
One invocation of the engine against one spec, writing into an output directory.
_Avoid_: Build, batch
