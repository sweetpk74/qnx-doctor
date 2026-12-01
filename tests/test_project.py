"""Tests for the project-wide checks (PJ rules)."""

import os
import tempfile
import unittest

from qnx_doctor.project import check_project

GOOD_BUILDFILE = (
    "[virtual=x86_64,elf +compress] .bootstrap = {\n"
    "    procnto -v\n}\n"
    "[+script] .script = {\n    sh &\n}\n"
    "libc.so.4\n"
)


def _run(root: str, files: dict[str, str]) -> set:
    """files: relative path -> contents. Returns the rule ids fired.

    check_project's contract is that scanned_files and file_texts use the
    same keys, so both are keyed by full path here.
    """
    texts = {}
    for rel, text in files.items():
        full = os.path.join(root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as handle:
            handle.write(text)
        texts[full] = text
    scanned = [os.path.join(root, rel) for rel in files]
    findings = check_project(root, scanned, texts)
    return {f.rule for f in findings}


class TestProjectChecks(unittest.TestCase):
    def test_clean_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = _run(tmp, {
                "README.md": "# My QNX app\nTargets QNX 8.0.\n",
                "LICENSE": "MIT License\n",
                "Makefile": "all:\n\techo hi\nclean:\n\trm -f *.o\n",
                "images/system.build": GOOD_BUILDFILE,
            })
            self.assertEqual(rules, set())

    def test_readme_claim_without_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = _run(tmp, {
                "README.md": "# Totally QNX\nThis runs on QNX 8.0!\n",
                "LICENSE": "MIT License\n",
                "main.py": "print('hello')\n",
            })
            self.assertIn("PJ001", rules)

    def test_buildfile_without_build_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = _run(tmp, {
                "README.md": "# My QNX app\n",
                "LICENSE": "MIT License\n",
                "images/system.build": GOOD_BUILDFILE,
            })
            self.assertIn("PJ002", rules)

    def test_missing_license_and_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = _run(tmp, {
                "images/system.build": GOOD_BUILDFILE,
                "Makefile": "all:\n\techo hi\nclean:\n\trm -f *.o\n",
            })
            self.assertIn("PJ003", rules)
            self.assertIn("PJ004", rules)

    def test_readme_without_qnx_claim_is_quiet(self):
        # A README that never mentions QNX cannot trigger PJ001.
        with tempfile.TemporaryDirectory() as tmp:
            rules = _run(tmp, {
                "README.md": "# A plain tool\nNothing to see here.\n",
                "LICENSE": "MIT License\n",
                "main.py": "print('hello')\n",
            })
            self.assertNotIn("PJ001", rules)


if __name__ == "__main__":
    unittest.main()
