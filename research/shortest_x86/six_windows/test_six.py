import itertools
import os
import unittest
from .proof import SPANS, audit, lengths, snapshot, validate, pairs
from ..joint_windows.reader import expert


class SixWindows(unittest.TestCase):
    def test_product(self):
        self.assertEqual({tuple(lengths(k)) for k in range(4096)},set(itertools.product(*SPANS)))
        self.assertEqual(lengths(1742),[32,1024,1536,65536,233472,4])
        for bad in (-1,4096,True):
            with self.assertRaises(ValueError):
                lengths(bad)

    def test_reader(self):
        src,_=expert(six=True)
        self.assertEqual(src.count('ppm.learn(y);'),1)
        self.assertIn('routing.advance(y,skip,config>>20);',src)
        self.assertIn('unsigned long long policy;',src)
        self.assertTrue(src.startswith('#define SIX_WINDOWS'))

    def test_sixth_vote(self):
        d=snapshot()
        validate(d)
        self.assertEqual(d['mask']>>63,1)
        cells=d['cells']
        flips=sum((cells[k][0]-cells[k][1])*(cells[l][0]-cells[l][1])<0
                  for k,l,_,_ in pairs(cells,5))
        self.assertEqual(flips,12)
        self.assertEqual(d['reduced_bytes']-d['main'],11)

    def test_invalid_receipts(self):
        for change in (
            lambda d:d['floors'].pop(),
            lambda d:d['tied'].__setitem__(0,1),
            lambda d:d['bounds'].reverse(),
            lambda d:d['cells'][63].reverse(),
            lambda d:d.update(mask=d['mask']&0xffffffff),
            lambda d:d.update(index=724),
            lambda d:d.update(total=d['total']-4),
            lambda d:d.update(reduced_bytes=d['reduced_bytes']+1),
            lambda d:d['dropped'].__setitem__(3,0),
        ):
            d=snapshot()
            change(d)
            with self.assertRaises(ValueError):
                validate(d)

    @unittest.skipUnless(os.getenv('PROOF_LEAN'),'set PROOF_LEAN')
    def test_certificate(self):
        result=audit(snapshot(),os.environ['PROOF_LEAN'])
        self.assertEqual(result['joint'],570944)
        self.assertEqual(result['minimum'],569283)
        self.assertEqual(result['bounds'],[479182,490199])
