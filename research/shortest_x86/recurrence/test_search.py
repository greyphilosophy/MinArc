import unittest
from .search import choose, plans, minimize


class TestSearch(unittest.TestCase):
    def test_legacy(self):
        for price, index in [(9, 1), (10, 0), (11, 0)]:
            self.assertEqual(choose([dict(total=10), dict(total=price)]), index)

    def test_phase(self):
        self.assertEqual(minimize((0, 1, 0, 1)), (0, 1))
        self.assertEqual(minimize((0, 1, 0)), (0, 1, 0))
        self.assertEqual(len(list(plans())), len(set(plans())))

    def test_every_phase_word(self):
        from itertools import product

        for word in product((0, 1), repeat=8):
            short = minimize(word)
            self.assertEqual(short * (8 // len(short)), word)
            self.assertEqual(len(short), len({word[i:] + word[:i] for i in range(8)}))

    def test_residual_recovery(self):
        # Check every filter on a deterministic mix of noise, runs and text.
        # Compare the batch phase cycle against the reader's scalar phase.
        import subprocess
        from pathlib import Path
        import tempfile
        from .search import HERE

        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "test"
            subprocess.run(
                [
                    "g++",
                    "-O2",
                    "-ffp-contract=off",
                    HERE / "test_filter.cpp",
                    "-o",
                    exe,
                ],
                check=True,
            )
            grid = plans([(0, 0, 1, 0, 0, 1, 1, 0), (0, 0, 0, 0, 0, 1, 1, 0)])
            spec = "".join(" ".join(map(str, p)) + "\n" for p in grid)
            subprocess.run([exe], input=spec.encode(), check=True)

    def test_generated_routes(self):
        from .routing import source
        from .search import model

        self.assertEqual(source([], "base"), model(None))
        for kind in ("joint", "split", "wide", "history", "fold"):
            text, _ = source([0, 1] * 4, kind)
            self.assertIn("position++)&1", text)
            self.assertNotIn("correction[fails&7]", text)

    def test_invalid_output(self):
        import tempfile
        from pathlib import Path
        from .runner import verify

        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(FileNotFoundError):
                verify(b"", Path(td))

    def test_ledger(self):
        from .audit import verify

        result = verify()
        self.assertEqual(result["count"], 12)
        self.assertLessEqual(result["total"], 570198)

    def test_corrupted_evidence(self):
        import json
        import shutil
        import tempfile
        from pathlib import Path
        from .audit import verify, HERE

        with tempfile.TemporaryDirectory() as td:
            w = Path(td) / "evidence"
            shutil.copytree(HERE / "evidence", w)
            for name, modify in [
                ("filters/prices", lambda data: data["rows"][1].update(total=1)),
                ("routes/prices", lambda data: data["rows"].pop()),
                ("native", lambda data: data.update(exact=False)),
                ("filters/screen", lambda data: data["rounds"][0]["ranked"].pop()),
            ]:
                path = w / (name + ".json")
                raw = path.read_text()
                data = json.loads(raw)
                modify(data)
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    verify(w)
                path.write_text(raw)
