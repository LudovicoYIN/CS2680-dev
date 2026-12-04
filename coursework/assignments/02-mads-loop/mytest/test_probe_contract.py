"""Check the regression gate independently from the model or any upstream task."""
import sys
from pathlib import Path
import tempfile
import textwrap
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from madsLoop import run_probe


class ProbeContract(unittest.TestCase):
    def check_source(self, body, expected):
        source = "import unittest\nimport sample\n\nclass Check(unittest.TestCase):\n" + textwrap.indent(
            textwrap.dedent(body).strip() + "\n", "    ")
        with tempfile.TemporaryDirectory() as temp:
            checkout = Path(temp)
            (checkout / "sample.py").write_text("def compute():\n    raise ValueError('invalid value')\n")
            code, output = run_probe(checkout, source)
        self.assertEqual(code, expected, output)

    def test_project_exception(self):
        self.check_source("def test_compute(self):\n    sample.compute()", 3)

    def test_ordinary_assertion(self):
        self.check_source("def test_value(self):\n    self.assertEqual(1, 2)", 3)

    def test_fixture_failure(self):
        self.check_source("""
            def setUp(self):
                self.fail("fixture failed")
            def test_value(self):
                self.assertEqual(1, 1)
        """, 1)

    def test_unrelated_import_error(self):
        self.check_source("def test_value(self):\n    import nonexistent_probe_example", 1)

    def test_expected_failure_is_not_a_pass(self):
        self.check_source("@unittest.expectedFailure\ndef test_value(self):\n    sample.compute()", 1)

    def test_one_skipped_next_to_one_passed(self):
        self.check_source("""
            def test_a(self):
                self.assertEqual(1, 1)
            @unittest.skip("not executed")
            def test_b(self):
                sample.compute()
        """, 1)

    def test_real_pass(self):
        self.check_source("def test_expected_exception(self):\n    with self.assertRaises(ValueError):\n        sample.compute()", 0)


if __name__ == "__main__":
    unittest.main()
