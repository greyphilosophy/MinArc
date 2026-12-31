import copy
import subprocess
import tempfile
import unittest
from pathlib import Path
from . import audit
from .bounds import packed_budget
from .search import FIXED, HERE, OLD, menu


class Groups(unittest.TestCase):
    def test_every_unlabeled_split(self):
        self.assertEqual(len(set(menu())), 23)
        masks = {mask for mask, split, adapt in menu() if split and adapt}
        canonical = {(m^15 if m&1 else m)
                     for m in range(1,15)}
        self.assertEqual(masks, canonical)
        for mask in masks:
            self.assertEqual({(s,a) for m,s,a in menu() if m==mask},
                             {(1,0),(0,1),(1,1)})

    def test_break_even(self):
        for delta in (-1,0,1):
            self.assertEqual(14449+delta <= packed_budget(OLD,FIXED,493761), delta<0)
        self.assertEqual(packed_budget(FIXED+493761,FIXED,493761), -1)

    def test_prices(self):
        self.assertEqual(audit.verify()['best'], OLD)
        rows = audit.read(HERE/'results.json')['rows']
        floor = audit.read(HERE/'floor.json')
        self.assertTrue(all(x['main'] >= floor['floor'] for x in rows if not x['plan'][2]))
        self.assertTrue(all(x['pruned'] for x in rows))
        for field in ('packed','first','total','limit','pruned','fixed'):
            bad = copy.deepcopy(rows)
            bad[0][field] = 0
            with self.assertRaises(ValueError):
                audit.check_rows(bad,floor)
        for bad in (rows[:-1],rows[::-1],rows+[rows[0]]):
            with self.assertRaises(ValueError):
                audit.check_rows(bad,floor)

    def test_replay_binding(self):
        rows = audit.read(HERE/'results.json')['rows']
        receipt = audit.read(HERE.parent/'vocabulary/native.json')
        for field, value in [('sha','bad'),('exact',False),('plan',[99,0,0])]:
            replay = audit.read(HERE/'replay.json')
            replay['rows'][1][field] = value
            with self.assertRaises(ValueError):
                audit.check_replays(rows,replay,receipt)

    def test_two_stream_reader(self):
        # Exercise real C++ arithmetic boundaries, including partial bytes,
        # arbitrary lookahead and per-symbol state updates without Calgary.
        with tempfile.TemporaryDirectory() as td:
            w = Path(td)
            subprocess.run(['g++','-std=c++17','-O2', HERE/'fixture.cpp',
                            '-o',w/'test'], check=True)
            subprocess.run([w/'test'], cwd=w, check=True)


if __name__ == '__main__':
    unittest.main()
