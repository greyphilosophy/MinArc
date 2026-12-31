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
