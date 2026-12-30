import json
from pathlib import Path
import tempfile
import unittest

from optimization.abstraction import ROOT, assemble, discover, execute
from optimization.vocabulary import search


class VocabularyTests(unittest.TestCase):
    def test_capture(self):
        plan = json.loads((ROOT/"examples/higher_order.json").read_text())
        wire, report = assemble(plan)
        self.assertEqual(report["specializations"], 2)
        self.assertEqual(len(wire)+36, 61)
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            execute(wire, work/"output", work)
            self.assertEqual((work/"output").read_bytes(), bytes([2,8,8]))

    def test_rejection(self):
        plan = json.loads((ROOT/"examples/higher_order.json").read_text())
        for args in ([True, "double"], [256, "double"], [1, 2], [1],
                     [0, "missing"], [0, "prefixThen"]):
            with self.assertRaises(ValueError):
                assemble(dict(plan, main=[["apply", "prefixThen", *args]]))
        plan["declare"][1]["body"] = [["apply", "prefixThen", "$x", "$f"]]
        with self.assertRaises(ValueError):
            assemble(plan)

    def test_literal(self):
        for raw in (b"", b"Z", bytes(range(256))):
            wire, report = search(raw)
            self.assertEqual(wire, bytes(3)+raw)
            self.assertEqual(report["total"], len(raw)+39)

    def test_dispatch(self):
        raw = b"".join(b"long_parameterized_phrase"+bytes([x]) for x in range(256))*2
        raw += b"".join(b"common%04d " % i for i in range(750))*10
        with tempfile.TemporaryDirectory() as td:
            _, report = discover(raw, Path(td))
        row = report["menu"][report["winner"]]
        self.assertLess(row["total"], len(raw))
        self.assertGreater(row["extra_index"], 0)
        self.assertTrue(any(r["arguments"] for r in report["menu"]))
        self.assertEqual(row["total"], min(r["total"] for r in report["menu"]))
