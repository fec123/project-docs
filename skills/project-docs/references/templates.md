# Project Documentation Templates

Use these concise structural skeletons when authoring a new doc for the first time. Omit any section that has no real content yet; never leave placeholder `TBD` or empty stubs behind.

---

## 1. Entry Hub (`README.md`)

Keep under ~40 lines. A reader or agent should grasp what the project does and where to go in 30 seconds.

````markdown
# <Project Name>

<1-2 sentence value proposition: what it does and how it works.>

## Documentation

- **User Docs**
  - [Quickstart](docs/user/quickstart.md) — First-time setup and deployment
  - [Guides](docs/user/guides.md) — Task-oriented how-to recipes
  - [Reference](docs/user/reference.md) — Config keys, CLI flags, and policy tables
- **Engineering Docs**
  - [Architecture](docs/ARCHITECTURE.md) — Module map, boundaries, and invariants
  - [Runbook](docs/RUNBOOK.md) — Day-2 operations, troubleshooting, and rollback
  - [ADRs](docs/adr/) — Architecture decision records

## Quick Verification

```bash
<1-2 safe local test/lint commands>
```
````

---

## 2. First-Time Setup Tutorial (`docs/user/quickstart.md`)

Audience: a new user or fresh agent on an undeployed machine with zero prior context.

````markdown
# Quickstart

> **Scope**: First-time setup on an undeployed machine only.
> If this machine is already configured, stop here and use [docs/RUNBOOK.md](../RUNBOOK.md).

## 0. Confirm Clean Starting State

```bash
<read-only check that aborts if already deployed>
```

## 1. Prerequisites & Tool Probe

| Tool | Probe Command | Install | Required |
|---|---|---|---|
| `<tool>` | `<tool> --version` | `<install cmd>` | Yes / Optional |

## 2. Clone & Sandbox Trial (Zero Host Mutation)

```bash
<clone + dry-run / trial command>
```

Expected output: `<exact success signal and exit code 0>`.

## 3. Initial Setup / Deploy

```bash
<idempotent setup command; never embed plaintext secrets>
```

## 4. Verification Gate

```bash
<post-setup verification command>
```

If verification fails, fix the root cause and re-run Step 3 instead of hand-patching target state.

## 5. Handoff

Once verification passes, switch to [docs/RUNBOOK.md](../RUNBOOK.md) for day-2 updates and rollback.
````

---

## 3. Reference (`docs/user/reference.md`)

Audience: users and agents looking up exact contracts. Single Source of Truth (SSOT) for config keys, CLI flags, schemas, and policy tables.

```markdown
# Reference

Single source of truth for configuration keys, managed components, and runtime policies.

## 1. Configuration Keys

| Key | Purpose | Default |
|---|---|---|
| `<key>` | <concise meaning> | `<default>` |

## 2. Components / CLI Surface

| Component / Command | Responsibility |
|---|---|
| `<path or subcommand>` | <exact behavior> |

## 3. Policy / Decision Matrix (when applicable)

| Decision | Trigger Condition | Owner |
|---|---|---|
| `<allow / ask / deny>` | <exact condition> | `<module>` |
```

---

## 4. Architecture (`docs/ARCHITECTURE.md`)

Matklad-style 1-page bird's-eye view for maintainers and agents. Focus on stable boundaries and invariants, not line-by-line code walkthroughs.

````markdown
# Architecture

Bird's-eye map of modules, ownership boundaries, and invariants. Historical rationale lives in [docs/adr/](adr/).

## 1. Module Map

```text
<dir-a>/    <one-line responsibility>
<dir-b>/    <one-line responsibility>
```

## 2. Core Boundaries & Invariants

1. **<Invariant name>**: <what must always hold and what owns it>.
2. **<Ownership boundary>**: <what this repo owns vs. external/host state>.
3. **<Integration / non-conflict boundary>**: <contracts with adjacent systems>.
````

---

## 5. Operator Runbook (`docs/RUNBOOK.md`)

Audience: operators on an already-deployed machine. Scenario-based: exact commands, expected output, and rollback.

````markdown
# Runbook

> **Scope**: Day-2 operations on an already-deployed machine.
> For first-time setup on a new machine, use [docs/user/quickstart.md](user/quickstart.md).

## 1. Standard Change & Deploy

```bash
<diff -> backup -> apply -> verify -> commit>
```

## 2. Drift Detection & Recovery

When verification fails, inspect the diff first:
- **Keep local change**: `<reconcile command>`
- **Revert to desired state**: `<backup + re-apply command>`

## 3. Local Validation (No Host Mutation)

```bash
<lint and sandbox test commands>
```

## 4. Rollback

- **Code rollback (preferred)**: `git revert <sha>` -> `<backup + apply>`
- **Emergency host restore**: `<exact backup location and restore procedure>`

## Guardrails

- <Hard operational prohibitions with brief reason>
````

---

## 6. Repo-Local RFC (`docs/specs/NNNN-slug.md`)

Use only on non-GitHub repositories or when an offline/repo-local RFC is explicitly requested (otherwise use GitHub Issues via `to-spec`).

```markdown
# RFC NNNN: <Short Title>

- **Status**: draft | approved | implemented | superseded
- **Owner**: <person or team>

## Problem & Goal

<User or engineering problem and concrete success criteria.>

## Proposed Design

<Module/interface/schema contracts. Avoid volatile line numbers.>

## Verification & Rollout

<How correctness is verified and how existing users migrate.>

## Post-Implementation Promotion

Once shipped, promote stable contracts to `docs/ARCHITECTURE.md` or `docs/user/reference.md` and update `Status` to `implemented`.
```
