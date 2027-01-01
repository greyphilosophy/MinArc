import os
import unittest
from .formats import FORMATS, fold
from .proof import snapshot, validate, audit, six


class CompactRoutes(unittest.TestCase):
    def test_frontier(self):
        data=snapshot()
        d=validate(data)
        candidates=data['masks']
        self.assertEqual(len(set(candidates)),12)
        for m in candidates:
            price=sum(pair[(m>>i)&1] for i,pair in enumerate(d['cells']))
            self.assertLessEqual(price,d['main']*six.UNIT)
            for fmt in FORMATS[:3]:
                self.assertEqual(fmt.decode(fmt.encode(m)),m)

    def test_early_stop(self):
        data=snapshot()
        data['replay']=None
        self.assertEqual(validate(data)['main'],493264)

    def test_edges(self):
        for fmt in FORMATS[:3]:
            for val in (0,1,2**(8*fmt.width)-1):
                raw=val.to_bytes(fmt.width,'little')
                self.assertEqual(fmt.encode(fmt.decode(raw)),raw)
            with self.assertRaises(ValueError):
                fmt.decode(b'')
            with self.assertRaises(ValueError):
                fmt.encode(1)

    def test_fold(self):
        _,j,i,m=six.snapshot()['dropped']
        self.assertEqual(j,3)
        idx,mask=fold(i,m)
        self.assertEqual(idx,590)
        for k in range(64):
            projected=(k&23)|((k&32)>>2)
            self.assertEqual((mask>>projected)&1,(m>>k)&1)
        with self.assertRaises(ValueError):
            fold(i,m^1)

    def test_corruption(self):
        for edit in (
            lambda d:d['masks'].pop(),
            lambda d:d['replay']['sizes'].__setitem__(0,1),
            lambda d:d['rows'][0].update(packed=1),
            lambda d:d['rows'][1].update(mask=0),
            lambda d:d['rows'][2].update(total=570937),
            lambda d:d['rows'][3].update(index=0),
        ):
            data=snapshot()
            edit(data)
            with self.assertRaises(ValueError):
                validate(data)

    @unittest.skipUnless(os.getenv('PROOF_LEAN'),'set PROOF_LEAN')
    def test_certificate(self):
        result=audit(snapshot(),os.environ['PROOF_LEAN'])
        self.assertEqual(result['ties'],5)
        self.assertEqual((result['six'],result['compact'],result['minimum']),
                         (570926,570914,569173))
