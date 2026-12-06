# Use libclang to read C++ headers

Reverse generation must read real C++ headers, including templates, namespaces, and overloads, which text matching cannot do reliably. The engine uses libclang through its Python bindings. The cost is a native dependency that must be installed wherever the engine runs. Declarations libclang cannot handle are skipped with a warning rather than failing the run.

Libclang is also used, in its tokenizer-only form, to find function bodies in existing `.cpp` files (#9). Tokens don't depend on the code compiling, which matters because the generated code is not self-contained until includes are handled (#17). Semantic parsing, which needs complete declarations, is for `fill` (#16).
