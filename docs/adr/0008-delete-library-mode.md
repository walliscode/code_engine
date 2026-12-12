# delete-library removes a whole library, and is the one mode that touches unnamed files

Amends the mode rules in ADR 0006 and issue #3. `delete-library` is a fifth mode. It removes the library directory, including hand-written files the spec never names, and then the directory itself. Every item is previewed and confirmed, and a missing library is refused.

ADR 0006 chose explicit modes so that a wrong mode is refused rather than silently overwriting work, and #3 said that no mode touches files the spec does not name, except `create`. `delete-library` departs from that on purpose: a library that is being retired has no spec left to list its files, and a per-file `delete` would leave hand-written files behind. We accepted the risk of deleting unlisted work, because each item is confirmed and git history holds anything committed. Every other mode keeps the rule from ADR 0006.

`namespace` is required only for modes that generate output (`create`, `update`, `extend`). `delete` needs `library` and `files`. `delete-library` needs only `library`.
