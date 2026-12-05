# The engine never writes function bodies

Generated files contain declarations, Doxygen comments, and fenced body regions only. Bodies are filled in by humans or AI after generation, so regeneration can be deterministic. Regeneration refuses to overwrite a file with hand edits outside its fences, so hand-written code is never silently lost.
