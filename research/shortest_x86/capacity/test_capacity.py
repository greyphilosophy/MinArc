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

    def test_update_efficiency(self):
        from .efficiency import record, report, summarize, validate_group
        evidence = record()
        rows = report(snapshot(),evidence)
        self.assertEqual(list(rows),list(PLANS))
        for row in rows.values():
            self.assertEqual(row['changed']+row['unchanged'],18014432)
            self.assertEqual(row['net_q24'],row['before']-row['after'])
            self.assertEqual(row['net_errors_prevented'],row['fixed']-row['broken'])
        evidence['base']['groups'][0]['saved'] += 1
        with self.assertRaises(ValueError):
            report(snapshot(),evidence)
        empty = dict(coded=1,improved=0,harmed=0,fixed=0,broken=0,errors=0,
                     before=1,after=1,saved=0,lost=0)
        validate_group(empty,1)
        tied = summarize(empty,10,61380)
        self.assertFalse(tied['excluded'])
        self.assertIsNone(tied['bits_per_change'])
        self.assertTrue(summarize(empty,10,61379)['excluded'])
        with self.assertRaises(ValueError):
            validate_group(dict(empty,broken=1),1)

    def test_live_plan_records(self):
        data = snapshot()
        archived = validate(data)[0]['winner']
        for row in data['full']:
            row['plan'] = PLANS[row['name']]
        self.assertEqual(validate(data)[0]['winner'],archived)
        data['full'][0]['plan'] = PLANS['wide']
        with self.assertRaises(ValueError):
            validate(data)
