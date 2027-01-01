"""Exercise the real Lean compiler with intentionally invalid fixtures."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from proofs.audit_axioms import audit


class AuditTests(unittest.TestCase):
    def check_bad(self, source, reason):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit):
                audit(Path(d), {Path("Bad.lean"): source})
            self.assertIn(reason, out.getvalue())

    def test_private_dependency(self):
        self.check_bad("private axiom bogus : False\n"
                       "private def hidden := bogus\ntheorem impossible : False := hidden",
                       "unexpected axiom")

    def test_placeholder(self):
        self.check_bad("set_option warningAsError false\nexample : False := by sorry",
                       "unexpected axiom sorryAx")

    def test_native(self):
        self.check_bad("example : 3 = 3 := by native_decide",
                       "unapproved compiler evaluation")
