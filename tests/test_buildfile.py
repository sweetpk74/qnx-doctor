"""Tests for the mkifs buildfile parser and BF rules."""

import os
import tempfile
import unittest

from qnx_doctor.buildfile import (
    _is_mkifs_buildfile,
    check_buildfile,
    parse_buildfile,
)

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")
GOOD_BUILD = os.path.join(EXAMPLES, "good-project", "good.build")
BAD_BUILD = os.path.join(EXAMPLES, "bad-project", "bad.build")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _rules(findings) -> set:
    return {f.rule for f in findings}


class TestGoodBuildfile(unittest.TestCase):
    def test_good_buildfile_is_clean(self):
        findings = check_buildfile(GOOD_BUILD, _read(GOOD_BUILD))
        self.assertEqual(findings, [],
                         f"expected no findings, got {findings}")


class TestBadBuildfile(unittest.TestCase):
    def setUp(self):
        self.findings = check_buildfile(BAD_BUILD, _read(BAD_BUILD))
        self.rules = _rules(self.findings)

    def test_each_expected_rule_fires(self):
        # BF012 is NOT expected: the bad fixture has a [+script] section
        # (it is unclosed, which is BF009), so "no script section" is false.
        expected = {
            "BF001", "BF002", "BF003", "BF004", "BF005", "BF006", "BF007",
            "BF008", "BF009", "BF010", "BF014", "BF015", "BF016",
            "BF017", "BF018", "BF019", "BF020", "BF022",
        }
        missing = expected - self.rules
        self.assertEqual(missing, set(),
                         f"rules that did not fire: {missing}")

    def test_no_unexpected_errors(self):
        # Every finding on the bad fixture must be a rule we know about.
        for finding in self.findings:
            self.assertTrue(finding.rule.startswith("BF"),
                            finding.rule)

    def test_bf011_not_fired_when_virtual_present(self):
        # The bad fixture has a [virtual=...] section, so BF011 must not fire.
        self.assertNotIn("BF011", self.rules)

    def test_bf013_not_fired_when_script_unclosed(self):
        # The script section is unclosed (BF009), not empty (BF013).
        self.assertNotIn("BF013", self.rules)


class TestMissingSections(unittest.TestCase):
    def test_no_virtual_no_script(self):
        text = "# just a data image\n[data=copy]\nls\n"
        findings = check_buildfile("x.build", text)
        rules = _rules(findings)
        self.assertIn("BF011", rules)
        self.assertIn("BF012", rules)

    def test_empty_script(self):
        text = ("[virtual=x86_64,elf +compress] .bootstrap = {\n"
                "    procnto -v\n}\n"
                "[+script] .script = {\n}\n")
        findings = check_buildfile("x.build", text)
        self.assertIn("BF013", _rules(findings))

    def test_boot_without_procnto(self):
        text = ("[virtual=x86_64,elf +compress] .bootstrap = {\n"
                "    startup-x86 -v\n}\n"
                "[+script] .script = {\n    sh &\n}\n")
        findings = check_buildfile("x.build", text)
        self.assertIn("BF010", _rules(findings))


class TestParser(unittest.TestCase):
    def test_inline_file_contents_not_parsed(self):
        # '#' and '[' inside an inline file are literal content, not syntax.
        text = ("[virtual=x86_64,elf +compress] .bootstrap = {\n"
                "    # not a comment, just text\n"
                "    procnto -v # [uid=0] is content here\n"
                "}\n"
                "[+script] .script = {\n    sh &\n}\n")
        entries, inlines = parse_buildfile(text)
        self.assertEqual(len(inlines), 2)
        self.assertTrue(all(f["closed"] for f in inlines))
        self.assertEqual(entries, [])
        findings = check_buildfile("x.build", text)
        self.assertEqual(findings, [])

    def test_xml_build_file_is_not_mkifs(self):
        xml = ('<?xml version="1.0" encoding="utf-8" ?>\n'
               '<project name="DotZLib" default="build">\n</project>\n')
        self.assertFalse(_is_mkifs_buildfile(xml))

    def test_comment_needs_space(self):
        text = ("[virtual=x86_64,elf +compress] .bootstrap = {\n"
                "    procnto -v\n}\n"
                "[+script] .script = {\n    sh &\n}\n"
                "ls# glued comment\n")
        findings = check_buildfile("x.build", text)
        self.assertIn("BF014", _rules(findings))

    def test_valid_perms_forms(self):
        text = ("[virtual=x86_64,elf +compress] .bootstrap = {\n"
                "    procnto -v\n}\n"
                "[+script] .script = {\n    sh &\n}\n"
                "[perms=0755] a\n[perms=*] b\n[perms=u+rwx] c\n")
        findings = check_buildfile("x.build", text)
        self.assertNotIn("BF006", _rules(findings))

    def test_image_size_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            big = os.path.join(tmp, "big.bin")
            with open(big, "wb") as handle:
                handle.write(b"x" * (2 * 1024 * 1024))
            text = ("[virtual=x86_64,elf +compress] .bootstrap = {\n"
                    "    procnto -v\n}\n"
                    "[+script] .script = {\n    sh &\n}\n"
                    "big.bin\n")
            findings = check_buildfile(
                os.path.join(tmp, "x.build"), text, max_image_size_mb=1)
            self.assertIn("BF021", _rules(findings))
            findings_ok = check_buildfile(
                os.path.join(tmp, "x.build"), text, max_image_size_mb=64)
            self.assertNotIn("BF021", _rules(findings_ok))


if __name__ == "__main__":
    unittest.main()
