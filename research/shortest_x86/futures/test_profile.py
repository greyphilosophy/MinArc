import itertools
import random
import struct
import tempfile
import unittest
from pathlib import Path
from . import profile
from .. import state_search
from ..recursive_contexts.futures import minimize, row, witness, synthesize


class ProfileTests(unittest.TestCase):
    def test_exhaustive(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            exe = folder/'test'
            profile.compile_tool(exe)
            rng = random.Random(12)
            inputs = [bytes(seq) for n in range(1,7) for seq in itertools.product(range(2),repeat=n)]
            inputs += [b'ABC'*21, b'ABACABAD', bytes(range(256)), rng.randbytes(89)]
            for data in inputs:
                with self.subTest(data=data[:10]):
                    r = profile.measure(data, folder, exe)
                    n = len(data)
                    m = next(j for j in range(1,n+1) if data.find(data[j:])<j)
                    self.assertEqual(r['states'],m)
                    rows = list(profile.rows((folder/'profile.bin').read_bytes()))
                    self.assertEqual(len(rows),n)
                    area = 0
                    for k,counts in enumerate(rows):
                        buckets = [set() for _ in range(256)]
                        for i in range(n-k):
                            buckets[data[i]].add(data[i+1:i+1+k])
                        self.assertEqual(counts,tuple(map(len,buckets)))
                        area += sum(counts)
                    self.assertEqual(area,r['distinct_nonempty'])
                    self.assertEqual(r['peak'],max(map(max,rows)))
                    buf = (folder/'profile.bin.positions').read_bytes()
                    k = r['width']
                    words = [data[i:i+k+1] for i, in struct.iter_unpack('<I',buf)]
                    self.assertEqual(words,sorted({data[i:i+k+1] for i in range(n-k)
                                                  if data[i]==r['byte']}))

    def test_minimal(self):
        self.assertEqual(row({2:6,4:3}),row({4:1,2:2}))
        labels = [i>>8 for i in range(65536)]
        ids,states,_,_ = minimize(labels)
        self.assertEqual(len(states),65536)
        self.assertEqual(witness(labels,0,256),b'')
        self.assertEqual(witness(labels,0,1),bytes([0]))
        self.assertNotEqual(ids[0],ids[1])
        self.assertIsNone(witness([0]*65536,1,2))
        summary,model = synthesize(b'AB'*1024)
        self.assertEqual(summary['states'],2)
        self.assertEqual(len(model['rows']),2)

    def test_suffix(self):
        # A repeated zero can have the same next 16 bytes and diverge later.
        x = bytes(65536)+b'Z'
        self.assertIsNone(state_search.obstruction(x))
        code,r = state_search.discover(x)
        self.assertEqual(r['conflict'],dict(unique_suffix=65536))
        self.assertEqual(r['lower'],len(code))
        self.assertIsNone(state_search.discover(bytes(len(x)))[1]['conflict'])
        with self.assertRaises(ValueError):
            state_search.certificate(bytes(len(x)),code,r)
        with self.assertRaises(ValueError):
            profile.generator(b'ABAB',4,0)
