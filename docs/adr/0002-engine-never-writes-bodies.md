# The engine never writes function bodies

Generated `.cpp` files contain declarations, Doxygen comments, and an empty `{ }` for each function. Bodies are written by humans or AI after generation. On regeneration the engine keeps existing body code, matched by each function's key (class, name, and parameter types), and refuses to continue if a body has no matching declaration. Bodies are kept as plain C++ rather than marked with comment fences, so the generated code stays ordinary, and only the tokenizer of libclang (ADR 0004) is needed to find them.
