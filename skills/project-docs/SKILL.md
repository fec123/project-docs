---
name: project-docs
description: Maintain lightweight user docs (Diataxis) and engineering docs (ARCHITECTURE.md, RUNBOOK.md, specs) for any Git repository without conflicting with mattpocock-skills (GLOSSARY.md, docs/adr/, to-spec). Activate when creating, updating, migrating, or auditing project documentation, or when code changes alter user-facing behavior, config/CLI contracts, architecture boundaries, or operator runbooks.
disable-model-invocation: false
---

# Project Documentation System

Apply this dual-track documentation system in any Git repository. On GitHub repositories (`.github/` exists or `git remote -v` points to `github.com`), pair with GitHub Issues (`to-spec` / `to-tickets`); on non-GitHub repositories, fall back to repo-local `docs/specs/`.

## Workflow

Choose the branch matching the task:

1. **Sync on code change (default)**:
   - Map each changed behavior, config/CLI contract, architecture boundary, or operator procedure to its single canonical doc in the Target Layout below.
   - Update affected docs in the same commit as the code change.
   - Verify any added or edited relative Markdown links resolve cleanly.
2. **Author a new doc**:
   - Inspect existing repo docs first; create a file only when real content exists (**lazy creation** — skip empty boilerplate).
   - Read [references/templates.md](./references/templates.md) for the target doc's structure and required sections.
3. **Migrate a brownfield repo or audit for drift**:
   - Run the bundled auditor: `python -X utf8 <skill-dir>/scripts/doc_audit.py <repo-root>` (see [scripts/doc_audit.py](./scripts/doc_audit.py)).
   - Read [references/migration-and-audit.md](./references/migration-and-audit.md) for the brownfield migration playbook, compat-stub pattern, and anti-rot audit checklist.

## Target Layout (Lazy Creation)

```text
README.md                 # 30-second entry hub linking to User Docs and Engineering Docs
docs/
  user/                   # Audience: end users (Diataxis)
    quickstart.md         # Tutorial: zero-assumption first-time setup / deploy
    guides.md             # How-to: task-oriented recipes (split to guides/ only when >300 lines)
    reference.md          # Reference: exact config keys, CLI flags, schemas, policy tables
  ARCHITECTURE.md         # Audience: maintainers & agents (1-page module map, boundaries, invariants)
  RUNBOOK.md              # Audience: operators (scenario-based commands + expected output + rollback)
  adr/                    # Owned by domain-modeling (mattpocock-skills): NNNN-slug.md
  specs/                  # Repo-local RFCs (non-GitHub repos, or when an offline RFC is requested)
```

## Non-Conflict Boundaries with `mattpocock-skills`

- **`GLOSSARY.md` / `GLOSSARY-MAP.md`**: Owned by `domain-modeling`. Read for ubiquitous language; keep canonical location at repo root (or per-context via `GLOSSARY-MAP.md`).
- **`docs/adr/NNNN-slug.md`**: Owned by `domain-modeling` (`ADR-FORMAT.md`). Keep all ADRs under `docs/adr/` and link relevant ADRs from `docs/ARCHITECTURE.md`.
- **Feature Specs & Tickets**:
  - On GitHub repos: default to GitHub Issues via `to-spec` / `to-tickets`.
  - On non-GitHub repos (or when an offline/repo-local RFC is explicitly requested): write `docs/specs/NNNN-slug.md`. Once shipped, promote stable contracts into `docs/ARCHITECTURE.md` or `docs/user/reference.md` and mark the spec `Status: implemented`.
- **Research Notes**: Leave primary-source investigation notes to the `research` skill.

## Core Invariants

1. **Live Truth vs. History**: `README.md`, `docs/user/*`, `docs/ARCHITECTURE.md`, and `docs/RUNBOOK.md` reflect current production behavior. Keep historical rationale append-only in `docs/adr/` (mark superseded decisions rather than rewriting history).
2. **Deployment vs. Operations Separation**: Keep zero-assumption first-time setup (`docs/user/quickstart.md`) strictly separate from deployed-machine day-2 operations (`docs/RUNBOOK.md`). Include an explicit scope banner at the top of each file pointing to the other so operators and fresh agents do not mix workflows.
3. **Single Source of Truth (SSOT) & Environment-First**: Keep each config table, schema, or procedure in one canonical doc and link to it from elsewhere. Leave volatile one-command lookups (`--help`, `package.json`) to the environment; document stable contracts, invariants, and gotchas.
4. **Same-Commit Sync**: Update affected docs in the same commit whenever code alters user-facing behavior, config/CLI contracts, module boundaries, or operator procedures.

## Completion Criteria

- Every changed behavior, contract, boundary, or operator command is reflected in its single canonical doc.
- No empty boilerplate files, competing `adr/`/`glossary` paths, or duplicated tables were introduced.
- When migrating, restructuring, or auditing docs, `doc_audit.py` reports 0 errors and all warnings are triaged.
