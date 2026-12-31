from pathlib import Path
import json, unittest, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import audit, check_published, ROOT, ledger
from graph import graphs, compile_graph, once


class ArchitectureTests(unittest.TestCase):
    def test_space(self):
        plans = list(graphs())
        self.assertEqual(len(set(plans)), 27)
        self.assertEqual(compile_graph("base", plans[0]), "base")
        for bad in [(2, 4, 0), (4, 1, 0), (1, 1, 2), (0, 1, 1)]:
            with self.assertRaises(ValueError):
                compile_graph("base", bad)
        with self.assertRaises(ValueError):
            once("aa", "a", "b")
        with self.assertRaises(ValueError):
            once("", "a", "b")

    def test_publication(self):
        self.assertEqual(check_published()["exact_bytes"], 3141622)

    def test_mutations(self):
        for path in [
            "selected.0",
            "screen.2.plan.0",
            "prices.5.total",
            "prices.5.observed",
            "prices.1.main",
            "winner",
            "native.files.3.offset",
            "native.output",
            "native.exact",
            "native.elf",
        ]:
            with self.subTest(path=path):
                r = json.loads((ROOT / "report.json").read_text())
                n = json.loads((ROOT / "native.json").read_text())
                d = r
                d["native"] = n
                keys = path.split(".")
                for k in keys[:-1]:
                    d = d[int(k) if k.isdigit() else k]
                k = keys[-1]
                d[int(k) if k.isdigit() else k] = -1
                with self.assertRaises(ValueError):
                    audit(r, n)

    def test_coverage(self):
        r = json.loads((ROOT / "report.json").read_text())
        n = json.loads((ROOT / "native.json").read_text())
        r["prices"].pop()
        with self.assertRaises(ValueError):
            audit(r, n)
        r = json.loads((ROOT / "report.json").read_text())
        r["screen"][0]["bits"] += 1
        self.assertNotEqual(ledger(r), (ROOT / "Ledger.lean").read_text())


if __name__ == "__main__":
    unittest.main()
