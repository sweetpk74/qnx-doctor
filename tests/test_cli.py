"""Tests for the CLI: exit codes, formats, and helper commands."""

import json
import os
import tempfile
import unittest

from qnx_doctor.cli import main, scan

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")


class TestCli(unittest.TestCase):
    def _copy_example_project(self, tmp: str, name: str) -> None:
        """Copy examples/<name> into tmp/<name> (a complete project)."""
        import shutil
        shutil.copytree(os.path.join(EXAMPLES, name),
                        os.path.join(tmp, name))

    def test_clean_project_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._copy_example_project(tmp, "good-project")
            self.assertEqual(main([os.path.join(tmp, "good-project")]), 0)

    def test_bad_buildfile_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._copy_example_project(tmp, "bad-project")
            self.assertEqual(main([os.path.join(tmp, "bad-project")]), 1)

    def test_fail_on_never_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._copy_example_project(tmp, "bad-project")
            self.assertEqual(main([os.path.join(tmp, "bad-project"),
                                   "--fail-on", "never"]), 0)

    def test_missing_path_exits_two(self):
        self.assertEqual(main(["/nonexistent/path/xyz"]), 2)

    def test_rules_lists_all(self):
        self.assertEqual(main(["--rules"]), 0)

    def test_explain_known_rule(self):
        self.assertEqual(main(["--explain", "BF001"]), 0)

    def test_explain_unknown_rule(self):
        self.assertEqual(main(["--explain", "ZZ999"]), 2)

    def test_json_output_is_valid(self):
        result = scan([os.path.join(EXAMPLES, "bad-project", "bad.build")])
        from qnx_doctor.report import render_json
        payload = json.loads(render_json(result))
        self.assertEqual(payload["tool"], "qnx-doctor")
        self.assertGreater(payload["summary"]["error"], 0)
        self.assertTrue(all("rule" in f for f in payload["findings"]))

    def test_severity_filter(self):
        result = scan([os.path.join(EXAMPLES, "bad-project", "bad.build")],
                      min_severity="error")
        severities = {f.severity for f in result.findings}
        self.assertEqual(severities, {"error"})


if __name__ == "__main__":
    unittest.main()
