# Project-level style and templates, with per-spec override

Generated output should look the same across a project, so doc style and template locations live in one root config file, `code_engine.yaml`. The engine ships default templates, and a project can override any of them. A spec may override the doc style for its own feature, because some features may need a different style. We chose a single root config over a style directory so the project's settings are visible in one place.

Settings follow the same layers: engine defaults, overridden by `code_engine.yaml`, overridden by the spec. Banner settings (`banner.char`, `banner.width`) work the same way as `doc_style`, so a project can set one banner for all features and a feature can change it.
