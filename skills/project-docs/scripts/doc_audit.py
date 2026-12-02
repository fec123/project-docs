#!/usr/bin/env python3
"""Zero-dependency documentation auditor for the project-docs skill.

Checks:
1. Broken or case-mismatched relative Markdown links (inline & reference-style).
2. Boundary conflicts with mattpocock-skills (competing adr/ or docs/glossary paths).
3. Empty or placeholder boilerplate documentation files.
4. Structural hygiene (oversized guides.md, quickstart/runbook cross-link, orphan docs).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from urllib.parse import unquote

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".pytest_cache",
}

ROOT_DOC_NAMES = ("README.md", "BOOTSTRAP.md", "INSTALL.md", "CONTRIBUTING.md")
EXTERNAL_SCHEMES = ("http://", "https://", "mailto:", "tel:", "file://", "data:", "javascript:")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
REF_DEF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)")
OPEN_FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
CLOSE_FENCE_RE = re.compile(r"^\s*(```+|~~~+)\s*$")
INLINE_CODE_RE = re.compile(r"(`+).*?\1")
PLACEHOLDER_RE = re.compile(r"\b(?:TBD|TODO:\s*fill|Lorem ipsum)\b|<INSERT\s", re.IGNORECASE)
MAX_GUIDES_LINES = 300


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" | "warning"
    path: str
    message: str

    def format(self) -> str:
        return f"[{self.severity.upper()}] {self.path}: {self.message}"


def _rel(repo_root: str, path: str) -> str:
    return os.path.relpath(path, repo_root).replace("\\", "/")


def _strip_code_and_comments(text: str) -> list[tuple[int, str]]:
    """Return (1-based line_no, text) excluding fenced code blocks, HTML comments, and inline code spans."""
    out: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    in_comment = False

    for idx, line in enumerate(text.splitlines(), start=1):
        if not in_comment:
            if not in_fence:
                m_open = OPEN_FENCE_RE.match(line)
                if m_open:
                    marker = m_open.group(1)
                    in_fence = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                    continue
            else:
                m_close = CLOSE_FENCE_RE.match(line)
                if m_close:
                    marker = m_close.group(1)
                    if marker[0] == fence_char and len(marker) >= fence_len:
                        in_fence = False
                        fence_char = ""
                        fence_len = 0
                continue

        # Strip HTML comments (single-line and multi-line)
        cleaned = line
        while True:
            if in_comment:
                end = cleaned.find("-->")
                if end == -1:
                    cleaned = ""
                    break
                cleaned = cleaned[end + 3 :]
                in_comment = False
            else:
                start = cleaned.find("<!--")
                if start == -1:
                    break
                end = cleaned.find("-->", start + 4)
                if end == -1:
                    cleaned = cleaned[:start]
                    in_comment = True
                    break
                cleaned = cleaned[:start] + cleaned[end + 3 :]

        cleaned = INLINE_CODE_RE.sub("", cleaned)
        out.append((idx, cleaned))
    return out


def _extract_target(raw_target: str) -> str:
    target = raw_target.strip()
    if target.startswith("<") and ">" in target:
        target = target[1 : target.index(">")].strip()
    else:
        parts = target.split(None, 1)
        target = parts[0] if parts else ""
    return target


def _exists_case_sensitive(repo_root: str, target_path: str) -> tuple[bool, bool]:
    """Return (exists_on_fs, exact_case_match) for target_path relative to repo_root."""
    if not os.path.exists(target_path):
        return False, False
    try:
        rel = os.path.relpath(target_path, repo_root)
    except ValueError:
        return True, True
    if rel in (".", "") or rel.startswith(".."):
        return True, True
    cur = repo_root
    for part in rel.replace("\\", "/").split("/"):
        if not part or part == ".":
            continue
        try:
            entries = os.listdir(cur)
        except OSError:
            return True, True
        if part not in entries:
            return True, False
        cur = os.path.join(cur, part)
    return True, True


def _collect_doc_files(repo_root: str) -> list[str]:
    files: list[str] = []
    seen_real: set[str] = set()
    try:
        root_entries = {e.lower(): e for e in os.listdir(repo_root)}
    except OSError:
        root_entries = {}
    for root_name in ROOT_DOC_NAMES:
        actual = root_entries.get(root_name.lower())
        if actual:
            p = os.path.join(repo_root, actual)
            if os.path.isfile(p):
                key = os.path.normcase(os.path.realpath(p))
                if key not in seen_real:
                    seen_real.add(key)
                    files.append(p)
    docs_dir = os.path.join(repo_root, "docs")
    if os.path.isdir(docs_dir):
        for dp, dns, fns in os.walk(docs_dir):
            dns[:] = sorted(d for d in dns if d not in IGNORED_DIRS)
            for fn in sorted(fns):
                if fn.lower().endswith(".md"):
                    p = os.path.join(dp, fn)
                    key = os.path.normcase(os.path.realpath(p))
                    if key not in seen_real:
                        seen_real.add(key)
                        files.append(p)
    return files


def audit_repo(repo_root: str) -> list[Finding]:
    repo_root = os.path.abspath(repo_root)
    if not os.path.isdir(repo_root):
        return [Finding("error", repo_root, "Repository root does not exist or is not a directory")]

    findings: list[Finding] = []
    doc_files = _collect_doc_files(repo_root)
    doc_rel_set = {_rel(repo_root, p) for p in doc_files}

    links_by_file: dict[str, set[str]] = {}
    inbound_links: dict[str, set[str]] = {r: set() for r in doc_rel_set}

    for path in doc_files:
        rel_path = _rel(repo_root, path)
        links_by_file[rel_path] = set()
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            findings.append(Finding("error", rel_path, f"Could not read UTF-8 file: {exc}"))
            continue

        visible_lines = _strip_code_and_comments(text)

        # 1. Empty / placeholder boilerplate check
        non_heading_body = [
            ln.strip()
            for _, ln in visible_lines
            if ln.strip() and not ln.lstrip().startswith("#") and ln.strip() not in ("---", "***", "___")
        ]
        if not non_heading_body:
            findings.append(Finding("warning", rel_path, "Empty boilerplate doc (no body content beyond headings)"))
        else:
            for line_no, ln in visible_lines:
                if PLACEHOLDER_RE.search(ln):
                    findings.append(
                        Finding("warning", rel_path, f"Line {line_no}: placeholder marker found ({ln.strip()[:60]})")
                    )
                    break

        # 2. Relative link resolution check (inline and reference-style definitions)
        file_dir = os.path.dirname(path)
        for line_no, ln in visible_lines:
            raw_targets = [m.group(1) for m in LINK_RE.finditer(ln)]
            m_ref = REF_DEF_RE.match(ln)
            if m_ref:
                raw_targets.append(m_ref.group(1))
            for raw_target in raw_targets:
                target = _extract_target(raw_target)
                if not target or target.startswith("#"):
                    continue
                lower = target.lower()
                if any(lower.startswith(scheme) for scheme in EXTERNAL_SCHEMES):
                    continue
                clean_target = unquote(target.split("#", 1)[0].split("?", 1)[0])
                if not clean_target:
                    continue
                if clean_target.startswith("/"):
                    resolved = os.path.normpath(os.path.join(repo_root, clean_target.lstrip("/")))
                else:
                    resolved = os.path.normpath(os.path.join(file_dir, clean_target))
                exists, exact_case = _exists_case_sensitive(repo_root, resolved)
                if not exists:
                    findings.append(Finding("error", rel_path, f"Line {line_no}: broken relative link -> {target}"))
                elif not exact_case:
                    findings.append(
                        Finding("error", rel_path, f"Line {line_no}: case-mismatched relative link -> {target}")
                    )
                else:
                    target_rel = _rel(repo_root, resolved)
                    links_by_file[rel_path].add(target_rel)
                    if target_rel in inbound_links and target_rel != rel_path:
                        inbound_links[target_rel].add(rel_path)

    # 3. Boundary conflicts with mattpocock-skills (domain-modeling owns docs/adr/ and root GLOSSARY.md)
    competing_adr_dirs = (
        ("docs/engineering/adr", "error"),
        ("docs/decisions", "warning"),
        ("docs/adrs", "warning"),
    )
    for rel_dir, sev in competing_adr_dirs:
        if os.path.isdir(os.path.join(repo_root, *rel_dir.split("/"))):
            findings.append(
                Finding(sev, rel_dir, "Competing ADR directory; domain-modeling owns docs/adr/NNNN-slug.md")
            )

    seen_glossaries: set[str] = set()
    for rel_dir in ("docs", "docs/user"):
        dpath = os.path.join(repo_root, *rel_dir.split("/"))
        if not os.path.isdir(dpath):
            continue
        try:
            entries = sorted(os.listdir(dpath))
        except OSError:
            continue
        for entry in entries:
            if entry.lower() == "glossary.md":
                full = os.path.join(dpath, entry)
                if os.path.isfile(full):
                    key = os.path.normcase(os.path.realpath(full))
                    if key not in seen_glossaries:
                        seen_glossaries.add(key)
                        findings.append(
                            Finding(
                                "warning",
                                _rel(repo_root, full),
                                "Competing glossary inside docs/; domain-modeling owns root GLOSSARY.md (or GLOSSARY-MAP.md)",
                            )
                        )

    # 4. Structural hygiene
    guides_path = os.path.join(repo_root, "docs", "user", "guides.md")
    if os.path.isfile(guides_path):
        try:
            with open(guides_path, encoding="utf-8") as fh:
                line_count = sum(1 for _ in fh)
            if line_count > MAX_GUIDES_LINES:
                findings.append(
                    Finding(
                        "warning",
                        "docs/user/guides.md",
                        f"Exceeds {MAX_GUIDES_LINES} lines ({line_count}); consider splitting into docs/user/guides/<topic>.md",
                    )
                )
        except (OSError, UnicodeDecodeError):
            pass  # Already reported during file scan

    qs_rel = "docs/user/quickstart.md"
    rb_rel = "docs/RUNBOOK.md"
    if qs_rel in doc_rel_set and rb_rel in doc_rel_set:
        qs_links = links_by_file.get(qs_rel, set())
        rb_links = links_by_file.get(rb_rel, set())
        if rb_rel not in qs_links:
            findings.append(
                Finding("warning", qs_rel, "Missing cross-link to docs/RUNBOOK.md for deployed-machine handoff")
            )
        if qs_rel not in rb_links:
            findings.append(
                Finding("warning", rb_rel, "Missing cross-link to docs/user/quickstart.md for first-time setup scope")
            )

    # 5. Orphan top-level managed docs (excluding root docs, ADRs, specs, and research notes)
    if any(r.lower() == "readme.md" for r in doc_rel_set):
        root_lower = {n.lower() for n in ROOT_DOC_NAMES}
        for rel_path in sorted(doc_rel_set):
            if rel_path.lower() in root_lower:
                continue
            if rel_path.startswith(("docs/adr/", "docs/specs/", "docs/research/")):
                continue
            if not inbound_links.get(rel_path):
                findings.append(
                    Finding("warning", rel_path, "Orphan doc: not linked from README.md or any other doc under docs/")
                )

    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit repository documentation against project-docs invariants")
    ap.add_argument("repo_root", nargs="?", default=".", help="Repository root directory (default: current directory)")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Emit findings as JSON")
    args = ap.parse_args()

    findings = audit_repo(args.repo_root)
    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]

    if args.as_json:
        print(
            json.dumps(
                {
                    "errors": len(errors),
                    "warnings": len(warnings),
                    "findings": [{"severity": f.severity, "path": f.path, "message": f.message} for f in findings],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for f in findings:
            print(f.format())
        print(f"doc-audit: {len(errors)} error(s), {len(warnings)} warning(s)")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
