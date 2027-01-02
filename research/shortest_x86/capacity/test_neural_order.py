import json
from pathlib import Path
import random
import tempfile
import unittest

from . import dual, neural_order as order


class NeuralOrderTests(unittest.TestCase):
    def test_layout(self):
        files = [b'abc', b'abc', b'01234']
        spans = [[5,11,0],[0,2,1],[2,5,0]]
        wire,_,expected = order.layout(b''.join(files),[3,3,5],spans,2)
        self.assertEqual(wire,b'c01234abcab')
        self.assertEqual(expected,order.frame(files))
        for bad in ([[0,4,0],[3,11,0]],[[0,2,0],[3,11,0]],
                    [[0,12,0]],[[0,11,1]],[[0,10,0]],[[0,11,2]]):
            with self.assertRaises(ValueError):
                order.layout(b''.join(files),[3,3,5],bad,2)

    def test_round_trip(self):
        rng = random.Random(19)
        files = [rng.randbytes(11001),rng.randbytes(12004),b'123']
        for mode in (0,1,2):
            spans = [[11002,23008,0],[0,11002,int(mode>0)]]
            blob,row = order.measure(files,('smoke',mode,spans))
            self.assertEqual(len(blob),row['reader']+row['stream'])
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'candidate'
                dual.standalone.write(path,blob)
                dual.replay(path,order.frame(files))
            self.assertEqual(len(row['switches']),2 if mode==2 else 1)

    def test_ledger(self):
        report = json.loads(Path(order.__file__).with_name('neural-order.json').read_text())
        rows = report['rows']
        plans = [(r['name'],r['mode'],r['spans']) for r in rows]
        lengths = report['lengths']
        idx,_ = order.certificate(lengths,plans,rows)
        self.assertEqual(idx,report['winner'])
        self.assertEqual(rows[idx]['total'],min(k for r in rows for k in r['builds'].values()))
        with self.assertRaises(ValueError):
            order.certificate(lengths,plans,rows[:-1])
        rows[0]['reader'] += 1
        with self.assertRaises(ValueError):
            order.certificate(lengths,plans,rows)

    def test_content(self):
        data = b'a'*65536+b'b'*65536+b'a'*65536
        spans = order.content_regions(data)
        self.assertEqual(spans,[[0,65536,0],[131072,196608,0],[65536,131072,1]])
