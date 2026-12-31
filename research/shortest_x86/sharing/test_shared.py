import json
from pathlib import Path
import tempfile
import unittest

from .run import BASE, HERE, cluster, generate, proposals, reader_inputs, select
from .verify import audit, certificate


class SharedTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((HERE / "report.json").read_text())

    def test_grouping(self):
        gradients = json.loads((HERE / "gradient.json").read_text())
        order = cluster(gradients)
        self.assertEqual(sorted(order), list(range(16)))
        self.assertEqual(order, self.report["rows"][-1]["plan"][1])
        self.assertEqual(cluster([[0] * 4 for _ in range(16)]), list(range(16)))
        self.assertEqual(len(list(proposals(order))), 26)

    def test_model(self):
        plans = [row["plan"] for row in self.report["rows"]]
        self.assertEqual(generate(*plans[0][1:]), BASE)
        factor = generate(*plans[13][1:])
        self.assertIn("correction[2][8]", factor)
        self.assertIn("active=correction[fails&1]", factor)
        self.assertIn("float(y)-finalP", factor)
        self.assertIn("hidden[2*i+0]+hidden[2*i+1]", factor)
        with self.assertRaises(ValueError):
            generate([0] * 16, 2, "global", True, 256)

    def test_permutation(self):
        order = self.report["rows"][-1]["plan"][1]
        model = generate(order, 1, "global", False, 256)
        keys = lambda s: s.split("U idx[]={")[1].split("};")[0].split(",")
        self.assertEqual(keys(model), [keys(BASE)[j] for j in order])
        mask = int(model.split("step*=((")[1].split(">>j")[0])
        for i, j in enumerate(order):
            self.assertEqual(mask >> i & 1, 15387 >> j & 1)

    def test_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader_inputs(Path(tmp))

    def test_ledger(self):
        self.assertEqual(select(self.report["rows"]), self.report["selected"])
        self.assertEqual(certificate(self.report), (HERE / "Ledger.lean").read_text())
        winner, case = audit(self.report)
        for mode in ("cached", "native"):
            path = HERE / (mode + ".json")
            if mode == "native" and not path.exists():
                continue
            replay = json.loads(path.read_text())
            self.assertEqual(winner["sha"], replay["image"])
            if mode == "cached":
                self.assertEqual(case["trace"], replay["trace"])
                self.assertTrue(replay["exact"])
            if replay["exact"]:
                self.assertEqual(replay["length"], 3141622)
                self.assertEqual(
                    replay["output"],
                    "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124",
                )

    def test_incomplete(self):
        self.report["full"].pop()
        with self.assertRaises(ValueError):
            audit(self.report)

    def test_corrupt(self):
        self.report["full"][0]["images"][0]["packed"] += 1
        with self.assertRaises(ValueError):
            audit(self.report)


class SpecializationTests(unittest.TestCase):
    def test_compile_once(self):
        from unittest.mock import patch
        from .run import measure
        with tempfile.TemporaryDirectory() as tmp, \
                patch('subprocess.run') as compiler, \
                patch('subprocess.check_output', return_value=b'1.0') as runs:
            w, builds = Path(tmp), {}
            for src in ("A", "B", "A"):
                measure(w, w, src, 32, builds)
            self.assertEqual(compiler.call_count, 2)
            self.assertEqual(runs.call_count, 3)
            self.assertNotEqual(builds["A"], builds["B"])
            self.assertEqual((w / "adaptive_expert.h").read_text(), "A")

    def test_synthesis(self):
        from .specialize import specialize
        raw = 'U3 b=post.forecast(pr)*2+1'
        self.assertEqual(specialize(raw, 0), raw)
        self.assertIn('v0-4096u<24576u', specialize(raw, -6))
        with self.assertRaises(ValueError):
            specialize(raw, 4097)
        with self.assertRaises(ValueError):
            specialize(raw + raw, 1)

    def test_sweep_certificate(self):
        from .specialize import CODED, FIXED
        s = json.loads((HERE / 'specialization.json').read_text())
        previous = json.loads((HERE / 'cached.json').read_text())
        self.assertEqual(s['length'], 3141622)
        self.assertEqual(s['output'], previous['output'])
        self.assertEqual(s['winner'], previous['image'])
        f = lambda d: d*(s['slope'] + s['count']*d)
        self.assertEqual(min(range(-4096, 4097), key=f), s['proposal'])
        rows = s['rows']
        self.assertEqual([r['delta'] for r in rows], [0, -6, -1, 1, -4096, 4096])
        self.assertEqual([r['packed'] for r in rows[:4]], [13233,13254,13254,13255])
        self.assertEqual(rows[0]['sha'], s['winner'])
        self.assertEqual(rows[0]['total'], 571239)
        for r in rows[:4]:
            self.assertEqual(r['events'], CODED)
            self.assertEqual(r['main'], 496323)
            self.assertEqual(r['total'], FIXED+r['main']+r['packed'])
        self.assertEqual([r['floor'] for r in rows[4:]], [571358,571281])
        for r in rows[4:]:
            self.assertLess(r['events'], CODED)
            self.assertGreater(r['floor'], rows[0]['total'])
