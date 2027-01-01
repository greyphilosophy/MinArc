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

class SchedulingTests(unittest.TestCase):
    def test_ready_chain_does_not_wait_for_unrelated_work(self):
        from threading import Event
        from proofs.audit_axioms import schedule
        released = Event()
        seen = []

        def run(module):
            seen.append(module)
            if module == 'slow':
                return released.wait(5)
            if module == 'child':
                self.assertIn('parent', seen)
                released.set()
            return True

        graph = {'slow': set(), 'parent': set(), 'child': {'parent'}}
        schedule(graph, run, lambda f: list(graph).index(f), 2)
        self.assertCountEqual(seen, graph.keys())

    def test_failed_import_never_releases_child(self):
        from proofs.audit_axioms import schedule
        seen = []
        with self.assertRaisesRegex(SystemExit, 'Blocked imports'):
            schedule({'parent': set(), 'child': {'parent'}},
                     lambda f: seen.append(f), str, 2)
        self.assertEqual(seen, ['parent'])

    def test_cycle_and_failed_leaf_are_fatal(self):
        from proofs.audit_axioms import schedule
        for deps in ({'a': {'b'}, 'b': {'a'}}, {'a': set()}):
            with self.assertRaises(SystemExit):
                schedule(deps, lambda f: False, str, 1)
