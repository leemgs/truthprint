"""CLI selftest should report both demo outcomes, including a core failure."""
import contextlib
import io
import unittest
from unittest.mock import patch

from truthprint import cli


class TestSelftest(unittest.TestCase):
    def test_all_demo_outcomes(self):
        for core_ok in (False, True):
            for linguistic_ok in (False, True):
                with self.subTest(core_ok=core_ok, linguistic_ok=linguistic_ok):
                    with patch.object(cli, "_demo_core", return_value=core_ok) as core, \
                         patch.object(cli, "_demo_linguistic", return_value=linguistic_ok) as linguistic, \
                         contextlib.redirect_stdout(io.StringIO()) as out:
                        result = cli.main(["selftest"])
                    core.assert_called_once_with()
                    linguistic.assert_called_once_with()
                    self.assertEqual(result, 0 if core_ok and linguistic_ok else 1)
                    self.assertIn("SELFTEST: " + ("PASS" if result == 0 else "FAIL"), out.getvalue())

if __name__ == "__main__":
    unittest.main()
