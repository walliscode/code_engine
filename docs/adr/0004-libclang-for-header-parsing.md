# Use libclang to read C++ headers

Reverse generation must read real C++ headers, including templates, namespaces, and overloads, which text matching cannot do reliably. The engine uses libclang through its Python bindings. The cost is a native dependency that must be installed wherever the engine runs. Declarations libclang cannot handle are skipped with a warning rather than failing the run.
