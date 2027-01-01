import json
import unittest
from .audit import HERE, audit, witness


class SplitTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((HERE/'measurements.json').read_text())

    def test_priorities(self):
        rows=audit(self.data)
        self.assertEqual([(x[0],x[1]) for x in rows[:3]],
                         [('obj2',9106),('book1',8946),('geo',4758)])
        self.assertEqual(sum(x[1] for x in rows),38093)
        self.assertEqual(witness(self.data),(HERE/'SplitPrices.lean').read_text())

    def test_corrupt(self):
        for field in ('output','side','main','header','elf','emitted','size','restart'):
            with self.subTest(field=field):
                data=json.loads(json.dumps(self.data))
                data['files']['book1'][field]=0
                with self.assertRaises(ValueError):
                    audit(data)

    def test_redistribution(self):
        rows=self.data['files']
        rows['obj1']['emitted']+=1
        rows['obj2']['emitted']-=1
        self.assertNotEqual(witness(self.data),(HERE/'SplitPrices.lean').read_text())
