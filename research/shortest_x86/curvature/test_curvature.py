import json, os, unittest
from pathlib import Path
from copy import deepcopy
from record import ROOT, select, verify, verify_native, certificate, compare_derivatives
from solve import expert
import numpy as np


class Test(unittest.TestCase):
    def setUp(self):
        old = Path.cwd()
        self.addCleanup(os.chdir, old)
        os.chdir(ROOT / "evidence")
        self.report = json.loads(Path("evidence.json").read_text())

    def test_prices(self):
        for added, winner in [(20, "new"), (21, "old"), (22, "old")]:
            rows = [dict(name="old", total=21), dict(name="new", total=added)]
            self.assertEqual(select(rows)["name"], winner)
        verify(self.report)
        self.assertEqual(certificate(self.report), (ROOT / "Ledger.lean").read_text())

    def test_reject_corruption(self):
        for field in ["packed", "main", "total", "handoff", "sha", "trace", "expert"]:
            r = deepcopy(self.report)
            v = r["rows"][3]
            v[field] = v[field] + 1 if type(v[field]) is int else "bad"
            with self.assertRaises(ValueError, msg=field):
                verify(r)

    def test_mixer(self):
        self.assertLess(compare_derivatives(), 1e-5)
        self.assertNotIn("fails&1u", expert([19, 78, 19, 78]))
        self.assertIn("fails&1u", expert([18, 78, 23, 83]))
        with self.assertRaises(ValueError):
            expert([0, 1, 2, 3])

    def test_grid(self):
        g, h = np.split(
            np.rint(np.loadtxt("project.txt")[:2, :3] * 1000).astype(int), [1], axis=1
        )

        def cost(z):
            v = np.array(z)
            return int(64 * (g[:, 0] @ v) + v @ h @ v)

        self.assertEqual(
            min((cost((i, j)), i, j) for i in range(-24, 105) for j in range(-64, 65)),
            (-430142292, -5, 14),
        )

    def test_native(self):
        n = json.loads(Path("native.json").read_text())
        verify_native(self.report, n)
        for field in ["output", "elf", "exact"]:
            bad = dict(n)
            bad[field] = False
            with self.assertRaises(ValueError):
                verify_native(self.report, bad)


if __name__ == "__main__":
    unittest.main()
