import unittest
from .experiment import windows, summarize, select


class Screening(unittest.TestCase):
    def test_retain(self):
        for cost, expected in [(11, None), (10, None), (9, 0)]:
            self.assertEqual(select([([10.0] * 4, cost)]), expected)

    def test_uncertain(self):
        self.assertIsNone(select([([1.0, 1.0, 1.0, 101.0], 2)]))
        self.assertEqual(summarize([1.0, 1.0, 1.0, 1.0]), (1.0, 0.0))

    def test_geometry(self):
        from .experiment import panels

        lengths = [32, 80, 800, 400000]
        spans = list(windows(lengths))
        self.assertEqual(len(spans), 16)
        for start, n, warm, q, i in spans:
            left = sum(lengths[:i]) + 8 * (lengths[i] * q // 32)
            right = sum(lengths[:i]) + 8 * (lengths[i] * (q + 1) // 32)
            self.assertLessEqual(left, start - warm)
            self.assertLessEqual(start + n, right)
            self.assertEqual((start | warm | n) % 8, 0)
        # A constant one bit saving per decision expands exactly.
        self.assertEqual(panels([s[1] for s in spans], lengths), [sum(lengths) / 8] * 4)
        with self.assertRaises(ValueError):
            list(windows([7]))

    def test_signs_and_dispersion(self):
        from .experiment import score
        from itertools import product

        for p in product((-2.0, 0.0, 7.0), repeat=4):
            self.assertLessEqual(score(p), min(p))
        self.assertEqual(select([([-1.0] * 4, -2)]), 0)
        self.assertEqual(select([([4.0] * 4, 3), ([5.0] * 4, 4)]), 0)
        for p in [[], [4.0] * 3, [float("nan")] * 4, [float("inf")] * 4]:
            with self.assertRaises(ValueError):
                summarize(p)

    def test_no_lookahead(self):
        from .audit import ROOT
        from .experiment import read, decisions
        import shutil, tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            w = Path(td)
            for name in (
                "filters.json",
                "early.json",
                "routes.json",
                "carry.json",
                "extra_early.json",
            ):
                shutil.copyfile(ROOT / name, w / name)
            self.assertEqual(decisions(w)["picks"], read(ROOT, "selection")["picks"])
            self.assertEqual(
                decisions(w, True)["picks"], read(ROOT, "carried_selection")["picks"]
            )

    def test_evidence(self):
        from .audit import verify

        self.assertEqual(verify()["count"], 50)

    def test_tamper(self):
        from .audit import ROOT, verify
        from .experiment import read
        from pathlib import Path
        import tempfile, shutil, json

        with tempfile.TemporaryDirectory() as td:
            w = Path(td) / "evidence"
            shutil.copytree(ROOT, w)
            for name, mutate in [
                ("native", lambda x: x.update(exact=False)),
                ("selection", lambda x: x["picks"]["both"].update(combined="bogus")),
                ("early", lambda x: x["prices"].update(base=1)),
                ("routes", lambda x: x["estimates"].pop()),
                ("priced_routes", lambda x: x["rows"].pop()),
                ("filters", lambda x: x["lengths"].pop()),
            ]:
                data = read(w, name)
                mutate(data)
                p = w / (name + ".json")
                p.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    verify(w)
                shutil.copyfile(ROOT / p.name, p)

    def test_carried_ranking_ignores_full_scores(self):
        from .audit import ROOT
        from .experiment import additional, read

        self.assertNotIn(
            read(ROOT, "oracle")["scores"].index(max(read(ROOT, "oracle")["scores"])),
            additional(ROOT),
        )
        self.assertEqual(len(additional(ROOT, True)), len(additional(ROOT)) + 1)
