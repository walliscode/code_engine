# Code Engine

A deterministic generator that turns an agreed YAML spec into C++ skeletons (headers, sources, Doxygen comments, and a CMake library target). Humans and AI agree on a spec before the engine runs; the engine never writes function bodies.

## Language

**Spec**:
A YAML file describing one small unit of work: a namespace, the files it produces, and the classes, members, and free functions in each. Lives at `docs/specs/<feature>.yaml`.
_Avoid_: Schema, contract, design doc

**Feature**:
The unit a spec covers, usually one per branch or commit. Names the spec file and the CMake target.
_Avoid_: Module, package

**Skeleton**:
A generated header or source file containing declarations, Doxygen blocks, and empty body regions ready to fill.
_Avoid_: Stub, scaffold, template output

**Declaration**:
A class, member, or free function signature in a skeleton. The spec is its only source of truth.
_Avoid_: Signature (when referring to the whole entry)

**Fence**:
A paired `BEGIN` / `END` comment marker around a body region a human or AI fills in. Regeneration preserves the contents of fences, except when a signature change removes the body.
_Avoid_: Marker region, protected block

**Overwrite**:
Regeneration replacing a declaration in a skeleton with the spec's version. Declarations are never preserved from a hand edit.
_Avoid_: Sync, update

**Removal**:
Deleting a declaration or file that the spec no longer declares.
_Avoid_: Cleanup, prune

**Change preview**:
The list of overwrites and removals a normal-mode run would make, shown before any write.
_Avoid_: Dry run, diff

**Force mode**:
A generation mode that applies every change in the preview without asking.
_Avoid_: Yes mode, non-interactive

**Signature-change mode**:
A dedicated mode that deletes the fenced body of any declaration whose signature changed, without asking.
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

**Spec hash**:
A digest of the spec, recorded in each generated file's header so stale output can be detected.
_Avoid_: Checksum, fingerprint

**Staleness check**:
A read-only command that regenerates skeletons in memory and fails if they differ from files on disk.
_Avoid_: Lint, verify

**Engine**:
The `code_engine` program: it validates a spec, renders templates, and writes skeletons and CMake files.
_Avoid_: Generator, tool

**Generation run**:
One invocation of the engine against one spec, writing into an output directory.
_Avoid_: Build, batch
