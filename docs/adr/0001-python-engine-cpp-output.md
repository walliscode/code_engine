# Python engine with Jinja2 templates, generating C++ skeletons

The engine is written in Python using Jinja2 templates, because mature template libraries and YAML parsing make deterministic rendering straightforward. The output language is C++ (C++17 by default, set per spec), kept behind a language-neutral internal model so further backends can be added later.
