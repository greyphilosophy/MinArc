"""Exhaustive oracles, conformance with the scalar checker and archive tests."""
import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import minarc
from . import bitpack
from .bench_frontier import examples
from .frontier import decision, search
from .frontier_check import verify, _price, _step
from .frontier_audit import first_steps
from .transforms import OPS, NAMES, reach, run, record, decode, step


def exhaustive(data, depth):
    # Deliberately no partial probes, equivalence classes or priority queue.
    for d in range(depth+1):
        for program in itertools.product(OPS, repeat=d):
            y = data
            for op in program:
                y = _step(y,op)
            yield 1+d+_price(y,len(y)), bytes(program), y


class TransformTests(unittest.TestCase):
    def test_inverse_and_prefix(self):
        x = bytes(range(256)) + random.Random(971).randbytes(256)
        for op in OPS:
            y = step(x,op)
            self.assertEqual(y,_step(x,op))
            self.assertEqual(step(y,op,True),x)
            self.assertEqual(step(step(x,op,True),op),x)
            for n in (0,1,26,27,28,63,64,65,255):
                self.assertEqual(y[:n],step(x[:n],op))
        for p in itertools.product(OPS,repeat=2):
            y = run(x,p)
            packet = b'V' + record(y,p)
            self.assertEqual(decode(packet,len(x)),x)

    def test_tight_prefix(self):
        x = bytes(range(73))
        for p in ([0,1], [21,13,3], [7,8,9], [2,19,16]):
            sample = run(x,p)
            y = sample + bytes(4096-len(sample))
            self.assertEqual(run(y,p,True)[:len(x)],x)
            self.assertEqual(bitpack.quote(y,4096)[0],bitpack.quote(sample,4096)[0])

    def test_target(self):
        # A length-three target, arbitrary earlier ones and an unreachable one.
        x = random.Random(811).randbytes(9)
        shortest = {}
        for _, p, y in exhaustive(x,3):
            shortest.setdefault(y,p)
        for y in list(shortest)[::199] + [x,bytes(9)]:
            p = reach(x,y,3)
            if y in shortest:
                self.assertEqual(len(p),len(shortest[y]))
                self.assertEqual(run(x,p),y)
            else:
                self.assertIsNone(p)
        self.assertNotIn(bytes(9),shortest)
        self.assertIsNone(reach(x,x[:-1],3))
        self.assertEqual(reach(x,x,0), b'')

    def test_unknown_tags(self):
        for bad in (b'', b'Z', b'V', b'V\x10', b'V\x10\x16', b'V\x30\x00\x01',
                    b'V\x00!', b'V\xc0', b'V\x09'):
            with self.assertRaises(ValueError):
                decode(bad,64)
        for depth in (-1,4):
            with self.assertRaises(ValueError):
                search(b'x',depth)
        with self.assertRaises(ValueError):
            search(b'x',2,-1)


class SearchTests(unittest.TestCase):
    def test_bounds_across_interruptions(self):
        rng = random.Random(937)
        for x, d in [(b'abcabcaaa',3), (bytes(range(7)),2), (bytes(129),2),
                     (rng.randbytes(111),2), (b'Q'*93,2), (bytes(range(256))*2,2)]:
            best = min(exhaustive(x,d))[0]
            lo, hi = 0, len(x)+1
            for limit in (0,1,7,21,44,170,None):
                s = search(x,d,limit,True)
                verify(x,s.certificate)
                self.assertTrue(lo <= s.lower <= best <= s.upper <= hi)
                if limit is not None:
                    self.assertLessEqual(s.stats['evaluated'],limit)
                self.assertEqual(decode(b'V'+s.packet,len(x)),x)
                lo, hi = s.lower, s.upper
            self.assertEqual((lo,hi),(best,best))

    def test_depth_two_winner(self):
        x = bytes(i*(i+1)//2 for i in range(12))
        s = search(x)
        self.assertEqual((s.lower,s.upper,s.path),(5,5,bytes([0,0])))
        self.assertGreater(s.stats['duplicates'],0)
        self.assertGreater(s.stats['pruned'],0)
        self.assertEqual(decision(5,5,4),'no')
        self.assertEqual(decision(5,5,5),'yes')
        self.assertEqual(decision(3,7,5),'unknown')
        self.assertEqual(decision(3,7,2),'no')
        self.assertEqual(decision(3,7,7),'yes')

    def test_branch_eligibility(self):
        x = bytes(range(32))
        expected = {}
        for cost,p,_ in exhaustive(x,2):
            if p:
                name = NAMES[p[0]]
                expected[name] = min(expected.get(name,cost),cost)
        rows = first_steps(x,2)
        self.assertEqual({r['first']:r['upper'] for r in rows},expected)
        for r in rows:
            self.assertEqual(r['lower'],r['upper'])
            self.assertEqual(r['improves_identity']=='yes',r['upper'] < search(x,0).upper)

    def test_corrupted_certificate(self):
        x = bytes(range(32))
        cert = search(x,2,None,True).certificate
        verify(x,cert)
        # The depth-one subtree alone also attains the optimum here.
        verify(x,dict(cert,depth=1))
        with self.assertRaises(ValueError):
            verify(x[::-1],cert)
        for bad in (dict(cert,upper=0),dict(cert,winner='ff'),dict(cert,depth=0),
                    dict(cert,lower=cert['lower']+1),dict(cert,source_sha256='')):
            with self.assertRaises(ValueError):
                verify(x,bad)
        bad = copy.deepcopy(cert)
        a = next(iter(bad['aliases']))
        bad['aliases'][a] = a
        with self.assertRaises(ValueError):
            verify(x,bad)
        # Discarding a competitive unexplored family cannot prove closure.
        partial = search(x,2,0,True).certificate
        with self.assertRaises(ValueError):
            verify(x,dict(partial,lower=partial['upper']))

    def test_known_depth_three(self):
        x = bytes((i*(i+1)*(i+2)//6)&255 for i in range(1024))
        limited = search(x,3,1)
        finished = search(x,3)
        self.assertLess(finished.upper,search(x,2).upper)
        self.assertEqual(finished.lower,finished.upper)
        self.assertLessEqual(limited.lower,finished.upper)
        self.assertLess(finished.upper,limited.upper)
        self.assertEqual(decode(b'V'+finished.packet,len(x)),x)


class IntegrationTests(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            src, arc, dst = (Path(temp)/name for name in ('input','archive','restored'))
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable,minarc.ROOT/'minarc.py',*args,'-j','1']))
            for x in (b'', b'q'*71, next(examples())[1], bytes(range(256))*18):
                src.write_bytes(x)
                log = cli('compress',src,arc,'--frontier','2')
                s = log['frontier']
                self.assertEqual(s['lower'],s['upper'])
                self.assertEqual(arc.stat().st_size,s['upper'])
                self.assertLessEqual(s['upper'],s['prior_bytes'])
                if len(x)==4096:
                    self.assertEqual(log['format'],'MNA7')
                    self.assertEqual(s['upper'],1628)
                if not x:
                    self.assertEqual(log['format'],'MNA1')
                cli('decompress',arc,dst)
                self.assertEqual(dst.read_bytes(),x)
                arc.unlink()
                dst.unlink()

    def test_mixed_members(self):
        from unittest.mock import patch
        from . import frontier
        # Make the first old member win and the second V win, without a
        # large native fit or enumerating the full page menu for the fill.
        x = b'Z' * minarc.MIB + next(examples())[1]
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src, dst, arc = (d/n for n in ('src','dst','archive'))
            src.write_bytes(x)
            real = frontier.search
            cached = real(x[:4096])
            def quick(raw,depth,limit):
                return cached if raw[0]==90 else real(raw,depth,limit)
            def fallback(raw,_):
                return b'RZ' if raw[0]==90 else b'\0'+raw
            with patch.object(minarc,'member',side_effect=fallback), \
                    patch.object(frontier,'search',side_effect=quick):
                stats = {}
                fmt = minarc.pack(src,arc,d,minarc.MIB,[],stats=stats,frontier_depth=2)
            self.assertEqual(fmt,'MNA7')
            self.assertEqual(stats['frontier']['wins'],1)
            self.assertEqual(arc.stat().st_size,stats['frontier']['upper'])
            minarc.recover(arc,dst,d,[])
            self.assertEqual(dst.read_bytes(),x)


if __name__ == '__main__':
    unittest.main()
