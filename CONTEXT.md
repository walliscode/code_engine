# Code Engine

A deterministic generator that turns an agreed YAML spec into C++ skeletons (headers, sources, Doxygen comments, and a CMake library target). Humans and AI agree on a spec before the engine runs; the engine never writes function bodies.

## Language

**Spec**:
A YAML file describing one small unit of work: a namespace, the files it produces, and the classes, members, and free functions in each. Lives at `docs/specs/<feature>.yaml`.
_Avoid_: Schema, contract, design doc

**Feature**:
The unit a spec covers, usually one per branch. Names the spec file and the CMake target.
_Avoid_: Module, package

**Skeleton**:
A generated header or source file containing declarations, Doxygen blocks, and empty body regions ready to fill.
_Avoid_: Stub, scaffold, template output

**Fence**:
A paired `BEGIN` / `END` comment marker around a body region a human or AI fills in. Regeneration preserves the contents of fences.
_Avoid_: Marker region, protected block

**Hand edit**:
Any change to a generated file outside its fences. Regeneration refuses to run over a file containing hand edits.
_Avoid_: Manual change, drift

**Spec hash**:
A digest of the spec, recorded in each generated file's header so stale output can be detected.
_Avoid_: Checksum, fingerprint

**Engine**:
The `code_engine` program: it validates a spec, renders templates, and writes skeletons and CMake files.
_Avoid_: Generator, tool

**Generation run**:
One invocation of the engine against one spec, writing into an output directory.
_Avoid_: Build, batch
