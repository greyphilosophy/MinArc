import random
import struct
import tempfile
import unittest
from pathlib import Path

import recipes as r


def fork():
    head = struct.pack('>4I', 256, 273, 17, 19)
    return head + bytes(range(240)) + b'A'*17 + head + b'end'


class Recipes(unittest.TestCase):
    def test_semantic_guards(self):
        self.assertEqual(r.articles(b'#! rnews 0\n#! rnews 3\nabc'), b'\0\0abc')
        for bad in (b'x', b'#! rnews 03\nabc', b'#! rnews 2\nabc',
                    b'#! rnews 1\n\0', b'#! rnews 0'):
            self.assertIsNone(r.articles(bad))
        raw = fork()
        self.assertEqual(len(r.resource(raw)), len(raw)-28)
        for i in [0, 6, 9, 14, 275]:
            tmp = bytearray(raw)
            tmp[i] ^= 1
            self.assertIsNone(r.resource(bytes(tmp)))
        self.assertIsNone(r.resource(raw[:-1]))
        self.assertEqual(r.lanes(b'abcdefghi', 4), b'aebfcgdhi')

    def test_recipe_grid(self):
        rng = random.Random(17)
        cases = [('news', b'#! rnews 3\nABC#! rnews 0\n'),
                 ('obj2', fork()), ('geo', rng.randbytes(253)),
                 ('pic', rng.randbytes(881)),
                 ('book1', b'Some Words some words ' * 80 + bytes(range(256))),
                 ('obj1', b'abc'), ('paper1', b'')]
        # Decode all variants together. The encoder starts fresh for every
        # frame, which tests isolation even after a different topology.
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            tool = r.compiler(work)
            frames, targets = [], []
            for name, raw in cases:
                options = list(r.menu(name, raw))
                self.assertEqual(len(options), len(dict(options)))
                for key, transformed in options:
                    frames.append(r.encode(tool, key, transformed))
                    targets.append(raw)
            self.assertEqual(len(frames), 172)
            r.replay(r.image(work, frames), {}, b''.join(targets))
            with self.assertRaises(ValueError):
                r.image(work, [b'']*256)

    def test_capacity(self):
        with self.assertRaises(ValueError):
            list(r.menu('pic', bytes(r.LIMIT+1)))

class Receipt(unittest.TestCase):
    def test_reject_incomplete_or_repriced_grid(self):
        import json
        for mutate in (
            lambda d: d['rows'].pop(),
            lambda d: d['rows'][4]['variants'].pop(),
            lambda d: d['rows'][0].update(selected=255),
            lambda d: d.update(total=d['total']-1),
            lambda d: d.update(output_sha256='0'*64),
        ):
            d = json.loads((r.HERE/'recipes.json').read_text())
            r.certificate(d)
            mutate(d)
            with self.assertRaises(ValueError):
                r.certificate(d)
