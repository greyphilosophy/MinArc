import os
import unittest
from .audit import snapshot, audit, validate
from .models import PLANS, render, tied
from .screen import fit, refine


class TestCapacity(unittest.TestCase):
    def test_plans(self):
        for name,(s,w,g) in PLANS.items():
            src,_ = render(name)
            self.assertIn(f"#define WIDTH {s}\n",src)
            self.assertEqual("activeWidth()" in src,bool(g))
            if s!=w:
                self.assertIn(f"struct WordVector {{ float v[{w}]; }}",src)
            else:
                self.assertEqual(tied(s),render(name))
        for n in [7,1025,32.0,True]:
            with self.assertRaises(ValueError):
                tied(n)

    def test_discovery(self):
        for index,ys in enumerate([[51,49,45,37],[60,50,40,30],[9,5,3,2]]):
            self.assertEqual(fit(ys)["model"],index)
        rows = [dict(width=8<<i,loss=abs(3-i)) for i in range(8)]
        self.assertEqual(refine(rows),[48,96])
        with self.assertRaises(ValueError):
            refine(rows[:-1])

    def test_incomplete(self):
        for change in [
            lambda d:d["full"].pop(),
            lambda d:d["full"][1]["rows"].pop(),
            lambda d:d["full"][1]["rows"][0].update(total=1),
            lambda d:d["full"][1].update(units=2**60),
            lambda d:d["extra"].clear(),
            lambda d:d["full"][4].update(plan=[128,128,0]),
        ]:
            data = snapshot()
            change(data)
            with self.assertRaises(ValueError):
                validate(data)

    @unittest.skipUnless(os.getenv("PROOF_LEAN"),"set PROOF_LEAN")
    def test_lean(self):
        result = audit(snapshot(),os.environ["PROOF_LEAN"])
        self.assertEqual(result["compact"],36)
        self.assertLessEqual(result["winner"]["total"],569445)
