"""Tests for the Makefile / common.mk checks (MK rules)."""

import os
import tempfile
import unittest

from qnx_doctor.makefile import check_makefile

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")
GOOD_COMMON = os.path.join(EXAMPLES, "good-project", "common.mk")
BAD_COMMON = os.path.join(EXAMPLES, "bad-project", "common.mk")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _rules(findings) -> set:
    return {f.rule for f in findings}


class TestGoodCommonMk(unittest.TestCase):
    def test_good_common_mk_is_clean(self):
        findings = check_makefile(GOOD_COMMON, _read(GOOD_COMMON))
        self.assertEqual(findings, [],
                         f"expected no findings, got {findings}")


class TestBadCommonMk(unittest.TestCase):
    def setUp(self):
        self.findings = check_makefile(BAD_COMMON, _read(BAD_COMMON))
        self.rules = _rules(self.findings)

    def test_expected_rules_fire(self):
        expected = {"MK001", "MK002", "MK003", "MK004", "MK005", "MK006",
                    "MK007", "MK008", "MK010"}
        missing = expected - self.rules
        self.assertEqual(missing, set(),
                         f"rules that did not fire: {missing}")

    def test_no_mk009_for_common_mk(self):
        # MK009 (no clean target) applies to Makefiles, not common.mk.
        self.assertNotIn("MK009", self.rules)


class TestMakefileRules(unittest.TestCase):
    def test_makefile_without_clean(self):
        text = "all:\n\techo hi\n"
        findings = check_makefile("Makefile", text)
        self.assertIn("MK009", _rules(findings))

    def test_makefile_with_clean_is_quiet(self):
        text = "all:\n\techo hi\nclean:\n\trm -f *.o\n"
        findings = check_makefile("Makefile", text)
        self.assertNotIn("MK009", _rules(findings))

    def test_usefile_missing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = ("ifndef QCONFIG\nQCONFIG=qconfig.mk\nendif\n"
                    "include $(QCONFIG)\nINSTALLDIR=usr/bin\n"
                    "USEFILE=$(PROJECT_ROOT)/missing.c\n"
                    "include $(MKFILES_ROOT)/qtargets.mk\n")
            findings = check_makefile(os.path.join(tmp, "common.mk"), text)
            self.assertIn("MK011", _rules(findings))

    def test_usefile_existing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "app.c"), "w") as handle:
                handle.write("int main(void) { return 0; }\n")
            text = ("ifndef QCONFIG\nQCONFIG=qconfig.mk\nendif\n"
                    "include $(QCONFIG)\nINSTALLDIR=usr/bin\n"
                    "USEFILE=$(PROJECT_ROOT)/app.c\n"
                    "include $(MKFILES_ROOT)/qtargets.mk\n")
            findings = check_makefile(os.path.join(tmp, "common.mk"), text)
            self.assertNotIn("MK011", _rules(findings))

    def test_usefile_name_variable_resolves_to_dir(self):
        # $(NAME) is the directory basename in the QNX recursive system.
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = os.path.join(tmp, "myapp")
            os.makedirs(app_dir)
            with open(os.path.join(app_dir, "myapp.c"), "w") as handle:
                handle.write("int main(void) { return 0; }\n")
            text = ("ifndef QCONFIG\nQCONFIG=qconfig.mk\nendif\n"
                    "include $(QCONFIG)\nINSTALLDIR=usr/bin\n"
                    "USEFILE=$(PROJECT_ROOT)/$(NAME).c\n"
                    "include $(MKFILES_ROOT)/qtargets.mk\n")
            findings = check_makefile(
                os.path.join(app_dir, "common.mk"), text)
            self.assertNotIn("MK011", _rules(findings))


if __name__ == "__main__":
    unittest.main()
