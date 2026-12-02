# Brownfield Migration Playbook & Anti-Rot Audit Checklist

Load this reference when adopting `project-docs` in an existing repository or auditing documentation health.

---

## Part 1: Brownfield Migration Playbook

Adopt the dual-track layout incrementally without breaking existing links or team habits:

1. **Inventory existing docs**:
   - List all root Markdown files (`README.md`, `INSTALL.md`, `BOOTSTRAP.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`, `RUNBOOK.md`, etc.) and everything under `docs/`.
   - Identify `mattpocock-skills` artifacts (`GLOSSARY.md`, `GLOSSARY-MAP.md`, `docs/adr/`) and leave them untouched in their canonical locations.
2. **Classify every existing file into one bucket**:
   - **Entry hub** -> `README.md` (trim down to a 30-second overview + navigation links).
   - **First-time setup / install** -> `docs/user/quickstart.md`.
   - **Task recipes / tutorials** -> `docs/user/guides.md` (split into `docs/user/guides/<topic>.md` only when >300 lines).
   - **Config keys, schemas, CLI flags, policy tables** -> `docs/user/reference.md`.
   - **System map, boundaries, invariants** -> `docs/ARCHITECTURE.md`.
   - **Day-2 ops, upgrades, incident/drift recovery, rollback** -> `docs/RUNBOOK.md`.
   - **Historical decisions** -> `docs/adr/NNNN-slug.md` (via `domain-modeling`).
   - **Completed design docs / old plans** -> promote any still-live contracts into `ARCHITECTURE.md` or `reference.md`, then archive or mark `Status: implemented` / `superseded`.
3. **Preserve external links with compat stubs**:
   - When moving a well-known root file (e.g., `BOOTSTRAP.md` -> `docs/user/quickstart.md`, `INSTALL.md` -> `docs/user/quickstart.md`), leave a 3-5 line compatibility stub at the old path pointing to the new canonical doc rather than silently breaking bookmarks or CI scripts.
   - Remove the stub only after downstream links are updated.
4. **Deduplicate to SSOT**:
   - When the same config table, flag list, or command sequence appears in `README.md` and `docs/`, keep it in the single canonical doc and replace copies with a relative link.
5. **Separate deployment from operations**:
   - Split mixed "setup + maintenance" docs into `docs/user/quickstart.md` (zero-assumption first-time setup) and `docs/RUNBOOK.md` (deployed-machine day-2 ops), adding a top-of-file scope banner to each that cross-links the other.
6. **Verify with `doc_audit.py`**:
   - Run `python -X utf8 <skill-dir>/scripts/doc_audit.py <repo-root>` and resolve all errors and relevant warnings before committing.

---

## Part 2: Doc-Drift & Anti-Rot Audit Checklist

Run this audit periodically, before major releases, or after large refactors:

1. **Automated structural check**:
   - Run `doc_audit.py` on the repository root.
   - Fix all broken relative links (`ERROR`).
   - Resolve any competing `adr/` or `glossary` paths (`ERROR` / `WARNING`).
   - Delete or populate any empty/placeholder docs (`WARNING`).
2. **Live-truth spot check against code**:
   - **`README.md`**: Do the quick verification commands still exist and pass? Do all navigation links match existing docs?
   - **`docs/user/quickstart.md`**: Do tool versions, install flags, and trial/setup commands match current scripts?
   - **`docs/user/reference.md`**: Compare config keys, defaults, CLI flags, and policy tables against actual source code / schemas; remove deleted keys and add missing ones.
   - **`docs/ARCHITECTURE.md`**: Does the module map match the current top-level directories? Are stated invariants still enforced by code/tests?
   - **`docs/RUNBOOK.md`**: Do update, drift-fix, and rollback commands match current tooling and paths?
3. **Spec & ADR lifecycle hygiene**:
   - Check `docs/specs/` for shipped features still marked `draft` or `approved`; promote stable contracts to `ARCHITECTURE.md` / `reference.md` and mark `implemented`.
   - Confirm no historical ADR in `docs/adr/` was silently rewritten; superseded decisions should have a status note pointing to the newer ADR.
4. **Size & sprawl check**:
   - Keep `README.md` scannable (<~40 lines), `ARCHITECTURE.md` ~1 page, and split `docs/user/guides.md` once it exceeds 300 lines.
