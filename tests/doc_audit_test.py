import os
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "skills", "project-docs", "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import doc_audit  # noqa: E402


def _write(root: str, rel: str, content: str) -> None:
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


class DocAuditTests(unittest.TestCase):
    def test_dogfood_self_has_zero_findings(self):
        findings = doc_audit.audit_repo(REPO_ROOT)
        self.assertEqual(findings, [], [f.format() for f in findings])

    def test_nonexistent_repo_root_and_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "does-not-exist")
            findings = doc_audit.audit_repo(missing)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].severity, "error")

            bad_path = os.path.join(tmp, "docs", "bad.md")
            os.makedirs(os.path.dirname(bad_path), exist_ok=True)
            with open(bad_path, "wb") as fh:
                fh.write(b"\xff\xfe\x00\x00")
            findings = doc_audit.audit_repo(tmp)
            self.assertTrue(any(f.severity == "error" and "UTF-8" in f.message for f in findings), findings)

    def test_broken_links_reference_links_and_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(
                tmp,
                "README.md",
                "# Demo\n\n"
                "See [Quickstart][qs] and [Broken](docs/missing.md).\n"
                "Inline `[Ignored](docs/does-not-exist.md)` and ``[DoubleTick](docs/ignored2.md)``.\n"
                "<!-- [Commented](docs/ignored3.md) -->\n"
                "External [Ext](https://example.com).\n"
                "```markdown\n[Fenced](docs/also-ignored.md)\n```\n\n"
                "[qs]: docs/user/quickstart.md\n",
            )
            _write(tmp, "docs/user/quickstart.md", "# Quickstart\n\nSee [Runbook](../runbook.md).\n")
            _write(tmp, "docs/RUNBOOK.md", "# Runbook\n\nSee [Quickstart](user/quickstart.md).\n")
            _write(tmp, "docs/research/notes.md", "# Research\n\nPrimary source findings.\n")
            findings = doc_audit.audit_repo(tmp)
            errors = [f for f in findings if f.severity == "error"]
            self.assertEqual(len(errors), 2, [f.format() for f in findings])
            self.assertTrue(any("docs/missing.md" in e.message for e in errors), errors)
            self.assertTrue(any("case-mismatched" in e.message and "../runbook.md" in e.message for e in errors), errors)
            self.assertFalse(any(f.path == "docs/research/notes.md" for f in findings), findings)

    def test_boundary_conflicts_and_structural_hygiene(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(
                tmp,
                "README.md",
                "# Demo\n\n[QS](docs/user/quickstart.md) [RB](docs/RUNBOOK.md) [G](docs/user/guides.md)\n",
            )
            _write(tmp, "docs/user/quickstart.md", "# Quickstart\n\nSetup steps only.\n")
            _write(tmp, "docs/RUNBOOK.md", "# Runbook\n\nOps steps only.\n")
            _write(tmp, "docs/user/guides.md", "# Guides\n\n" + ("line\n" * 305))
            _write(tmp, "docs/user/orphan.md", "# Orphan\n\nNobody links here.\n")
            _write(tmp, "docs/user/empty.md", "# Empty Stub\n")
            _write(tmp, "docs/engineering/adr/0001-bad.md", "# Bad ADR\n\nWrong dir.\n")
            _write(tmp, "docs/GLOSSARY.md", "# Glossary\n\nWrong place.\n")

            findings = doc_audit.audit_repo(tmp)
            msgs = [(f.severity, f.path, f.message) for f in findings]

            self.assertTrue(any(sev == "error" and path == "docs/engineering/adr" for sev, path, _ in msgs), msgs)
            glossary_warnings = [f for f in findings if f.severity == "warning" and "glossary" in f.message.lower()]
            self.assertEqual(len(glossary_warnings), 1, glossary_warnings)
            self.assertTrue(any(sev == "warning" and path == "docs/user/guides.md" and "300" in m for sev, path, m in msgs), msgs)
            self.assertTrue(any(sev == "warning" and path == "docs/user/quickstart.md" and "RUNBOOK" in m for sev, path, m in msgs), msgs)
            self.assertTrue(any(sev == "warning" and path == "docs/RUNBOOK.md" and "quickstart" in m for sev, path, m in msgs), msgs)
            self.assertTrue(any(sev == "warning" and path == "docs/user/orphan.md" and "Orphan" in m for sev, path, m in msgs), msgs)
            self.assertTrue(any(sev == "warning" and path == "docs/user/empty.md" and "Empty" in m for sev, path, m in msgs), msgs)


if __name__ == "__main__":
    unittest.main()
