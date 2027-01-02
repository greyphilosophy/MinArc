import json
import unittest
from .persistence import HERE, audit, survival


class PersistenceTests(unittest.TestCase):
    def test_reversals_and_silence(self):
        import numpy as np
        x=np.zeros((16,2,2),dtype=np.int64)
        x[:,0,0]=[100,-100]*8
        x[5]=0
        y=survival(x.cumsum(axis=0).astype('<u4'),1)
        self.assertEqual(y['1']['starts'],14)
        self.assertEqual(y['1']['matches'],13)
        self.assertEqual(y['1']['aligned'],0)
        self.assertEqual(y['2']['aligned'],12)

    def test_constant_removed(self):
        import numpy as np
        from .spectrum import WAVE
        signal=np.full(64*16,31,dtype=np.int64)
        cols=np.array([[WAVE[(t*16//256+j)%16] for j in (0,4)]
                       for t in range(len(signal))])
        prefix=(signal[:,None]*cols).reshape(16,64,1,2).sum(axis=1).cumsum(axis=0).astype('<u4')
        self.assertEqual(survival(prefix,1)['1']['matches'],15)
        self.assertEqual(survival(prefix,1,(signal,[16]))['1']['starts'],0)

    def test_receipts(self):
        data=json.loads((HERE/'persistence.json').read_text())
        audit(data)
        data['pic']['policies']['energy']['stream']+=1
        with self.assertRaises(ValueError):
            audit(data)
