## Agent skills

### Issue tracker

Issues are tracked as GitHub issues in `walliscode/code_engine`, using the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Triage uses the default five-label vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: one `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Workflow rules

- All work is done on a branch. Never commit directly to `main`; merge into `main` only through a reviewed pull request.
- Every pull request must include pseudocode and Mermaid diagrams describing each workflow the change touches.
