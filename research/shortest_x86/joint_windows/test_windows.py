import itertools
import os
import unittest
from .proof import SPANS, audit, lengths, snapshot, validate
from .reader import expert


class JointWindows(unittest.TestCase):
    def test_full_product(self):
        self.assertEqual({tuple(lengths(i)) for i in range(1024)},set(itertools.product(*SPANS)))
        self.assertEqual(lengths(598),[32,256,2048,16384,233472])
        self.assertEqual(lengths(724),[8,256,2048,65536,233472])
        with self.assertRaises(ValueError):
            lengths(1024)

    def test_common_update(self):
        src,_=expert()
        self.assertEqual(src.count('ppm.learn(y);'),1)
        self.assertIn('routing.advance(y,skip,config>>22);',src)

    def test_incomplete(self):
        for change in [
            lambda d:d['floors'].pop(),
            lambda d:d['cells'].pop(),
            lambda d:d.update(mask=0),
            lambda d:d.update(index=598),
            lambda d:d.update(total=d['total']-8),
            lambda d:d['floors'].__setitem__(0,1),
            lambda d:d['cells'][0].__setitem__(0,0),
        ]:
            d=snapshot()
            change(d)
            with self.assertRaises(ValueError):
                validate(d)

    @unittest.skipUnless(os.getenv("PROOF_LEAN"),"set PROOF_LEAN")
    def test_proof(self):
        result=audit(snapshot(),os.environ["PROOF_LEAN"])
        self.assertEqual(result["joint"],570913)
        self.assertEqual(result["minimum"],569283)
