# project-docs

Lightweight, conflict-free dual-track documentation system for any Git repository, packaged as a native **Antigravity Plugin** (and directly usable as a standalone skill in other agent harnesses).

## What's Included

- **`skills/project-docs/SKILL.md`**: Core workflow (same-commit sync, lazy authoring, brownfield migration & audit), target layout, core invariants, and zero-conflict boundaries with `mattpocock-skills` (`domain-modeling`, `to-spec`, `research`).
- **`skills/project-docs/references/templates.md`**: Concise skeletons for `README.md`, `docs/user/quickstart.md`, `docs/user/reference.md`, `docs/ARCHITECTURE.md`, `docs/RUNBOOK.md`, and repo-local RFCs (`docs/specs/NNNN-slug.md`).
- **`skills/project-docs/references/migration-and-audit.md`**: Brownfield migration playbook (compat-stub pattern, SSOT deduplication, deployment vs. operations split) and anti-rot audit checklist.
- **`skills/project-docs/scripts/doc_audit.py`**: Zero-dependency Python auditor checking broken/case-mismatched relative links (inline & reference-style), `mattpocock-skills` boundary conflicts, empty/placeholder docs, oversized `guides.md`, quickstart/runbook cross-links, and orphan docs.

## Install

### Antigravity CLI

```bash
agy plugin install https://github.com/fec123/project-docs
```

### Other Agent Harnesses

Copy `skills/project-docs/` into your workspace or global skills directory (e.g., `.agents/skills/project-docs/`).

## Quick Verification

```bash
python -X utf8 -m unittest discover -s tests -p "*_test.py" -v
python -X utf8 skills/project-docs/scripts/doc_audit.py . --strict
```
