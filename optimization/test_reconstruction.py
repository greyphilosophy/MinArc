"""Exact small oracles, actual graph packets and MinArc General integration."""
import itertools
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import minarc
from . import graph_codec as g
from .reconstruction import Action, Plan, arborescence, bounded, verify
from .test_segments import _sequence


def exhaustive(n, menu):
    # Price every possible order independently. Given the order, all legal
    # record choices for different destinations are independent.
    costs = []
    for order in itertools.permutations(range(n)):
        cost = ready = 0
        for i in order:
            cost += min(a.price for a in menu if a.target == 1 << i and a.needs | ready == ready)
            ready |= 1 << i
        costs.append(cost)
    return min(costs)


class SolverTests(unittest.TestCase):
    def test_exhaustive(self):
        rng = random.Random(1287)
        for n in range(1, 6):
            for _ in range(30):
                menu = [Action(1 << i, 0, rng.randrange(5, 14)) for i in range(n)]
                for i, j in itertools.permutations(range(n), 2):
                    menu.append(Action(1 << i, 1 << j, rng.randrange(12)))
                expected = exhaustive(n, menu)
                self.assertEqual(arborescence(n, menu).cost, expected)
                self.assertEqual(bounded(n, menu).cost, expected)
                for i, j, k in itertools.permutations(range(n), 3):
                    if j < k:
                        menu.append(Action(1 << i, (1 << j) | (1 << k), rng.randrange(8)))
                self.assertEqual(bounded(n, menu).cost, exhaustive(n, menu))

    def test_nested_cycles_and_late_seed(self):
        # 0 and 1 form a cycle inside another cycle with 2.
        menu = [Action(1,0,50), Action(2,0,50), Action(4,0,9),
                Action(1,2,1), Action(2,1,1), Action(4,2,1), Action(2,4,2)]
        tree = arborescence(3, menu)
        self.assertEqual(tree.order, (2,6,3))
        self.assertEqual(tree.cost, 12)
        self.assertEqual(sum(mask.bit_count() > 1 for mask, _ in tree.cuts), 2)
        with self.assertRaises(ValueError):
            verify(3, menu, replace(tree, cuts=((1,12),)))
        with self.assertRaises(ValueError):
            verify(3, menu, replace(tree, order=(3,6,2)))
        dp = bounded(3, menu)
        with self.assertRaises(ValueError):
            verify(3, menu, replace(dp, potentials=(0,)*7+(12,)))

    def test_invalid_menu(self):
        a = Action(1,0,1)
        for menu in ([], [a, Action(1,1,1)], [a,Action(1,2,1)], [a,Action(1,0,-1)]):
            with self.assertRaises(ValueError):
                bounded(1, menu)
        with self.assertRaises(ValueError):
            verify(1,[a],Plan((0,0),2))
        with self.assertRaises(ValueError):
            arborescence(3, [a,Action(2,0,1),Action(4,0,3),Action(4,3,1)])


class CodecTests(unittest.TestCase):
    def test_multi_parent(self):
        rng = random.Random(55)
        a, b = rng.randbytes(128), rng.randbytes(128)
        c = bytes(u ^ v for u,v in zip(a,b))
        blocks = [a,b,c]
        menu, bodies, tree, plan = g.optimize(blocks)
        self.assertEqual(tree.cost - plan.cost, 128)
        self.assertTrue(plan.potentials)
        self.assertEqual(plan.cost, exhaustive(3, menu))
        raw = b''.join(blocks)
        packet = g.encode(raw)
        self.assertEqual(packet[1], g.GRAPH)
        self.assertEqual(packet[4:], b''.join(bodies[i] for i in plan.order))
        self.assertEqual(g.decode(packet, len(raw)), raw)
        for i in range(len(packet)):
            with self.assertRaises(ValueError):
                g.decode(packet[:i], len(raw))
        for bad in (packet+b'x', b'G\xff'+packet[2:], b'G\x02\xff\xff'):
            with self.assertRaises(ValueError):
                g.decode(bad, len(raw))

    @unittest.skipUnless(importlib.util.find_spec('scipy'), 'optional SciPy solver')
    def test_integer_certificate(self):
        from .graph_proof import integer_plan
        x = random.Random(55).randbytes(128)
        y = random.Random(56).randbytes(128)
        menu, _, tree, plan = g.optimize([x, y, bytes(i^j for i,j in zip(x,y))])
        self.assertEqual(integer_plan(3, menu[:9], tree).cost, 399)
        self.assertEqual(integer_plan(3, menu, plan).cost, 271)

    def test_independent_seed_from_later_block(self):
        last = random.Random(2).randbytes(64)
        blocks = [last + bytes(64), last]
        menu, bodies, _, plan = g.optimize(blocks)
        self.assertEqual([menu[i].target for i in plan.order], [2,1])
        self.assertEqual(menu[plan.order[1]].needs, 2)
        body = b''.join(bodies[i] for i in plan.order)
        self.assertEqual(g._read_graph(body,192), b''.join(blocks))

    def test_all_record_variants(self):
        # Exercise every reference even if the standalone segment path wins.
        base = random.Random(729).randbytes(128)
        for tail in (base[::-1], base[:-1]+b'!', base[::-1][:-1]+b'!', base[:17]):
            blocks = [base, tail]
            menu, bodies, tree, plan = g.optimize(blocks)
            verify(2, menu, plan)
            for i in (2,3):
                seed = 1 if i == 2 else 0
                raw = b''.join(blocks)
                self.assertEqual(g._read_graph(bodies[seed]+bodies[i], len(raw)), raw)
        self.assertEqual(g.RECORD.unpack_from(bodies[2])[1], 2)

    def test_graph_rejects_invalid_dependencies(self):
        rec = g.RECORD.pack
        seed = rec(0,0,g.LITERAL,128) + bytes(128)
        for body in (rec(0,2,g.COPY,0)+seed, seed+seed, seed+rec(1,2,g.COPY,0),
                     seed+rec(1,4,g.COPY,0), seed+rec(1,1,g.COPY,0)+b'!',
                     seed+rec(1,0,g.COPY,0), seed+rec(1,1,g.PATCH,1)+b'x'):
            with self.assertRaises(ValueError):
                g._read_graph(body, 256)

    def test_tail_and_page_boundaries(self):
        rng = random.Random(27)
        for n in (1,127,128,129,1025,65535,65536,65537):
            raw = rng.randbytes(n)
            packet = g.encode(raw)
            self.assertEqual(g.decode(packet, n), raw)


class ArchiveTests(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            src, dst, out = (Path(temp)/p for p in ('in','packet','out'))
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, minarc.ROOT/'minarc.py', *args, '-j', '1']))
            for raw in (bytes(2730)+_sequence(1366,27,2), b'x'*1024):
                src.write_bytes(raw)
                log = cli('compress',src,dst,'--reconstruct')
                self.assertLessEqual(dst.stat().st_size,log['reconstruction']['prior_bytes'])
                self.assertEqual(log['format'], 'MNA6' if len(raw)==4096 else 'MNA1')
                cli('decompress',dst,out)
                self.assertEqual(out.read_bytes(),raw)
                dst.unlink()
                out.unlink()

    def test_bank_observes_graph_member(self):
        # Force a mixed archive without making a particular bank win depend
        # on libz or the native optimizer. A later carry needs the first page.
        from bank_codec import Bank
        import hashlib
        first = b'A' * minarc.MIB
        tail = b'ABCD'*512
        page = g.encode(first[:65536])
        first_packet = b'G'+page[1:]*16
        with Bank() as bank:
            bank.observe(first)
            last_packet, _ = bank.encode(tail, force=0)
        def frame(raw, packet):
            return minarc.FRAME.pack(len(raw),len(packet),hashlib.sha256(packet).digest())+packet
        with tempfile.TemporaryDirectory() as td:
            temp = Path(td)
            src, out = temp/'packet', temp/'out'
            for flag in (minarc.BANK_FLAG,0):
                head = minarc.HEADER.pack(b'MNA6',len(first+tail),minarc.MIB|flag,
                                          hashlib.sha256(first+tail).digest())
                src.write_bytes(head+frame(first,first_packet)+frame(tail,last_packet))
                if flag:
                    minarc.recover(src,out,temp,[])
                    self.assertEqual(out.read_bytes(),first+tail)
                else:
                    with self.assertRaises(ValueError):
                        minarc.recover(src,out,temp,[])


if __name__ == '__main__':
    unittest.main()
