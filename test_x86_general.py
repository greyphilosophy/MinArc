import json
from importlib.util import find_spec
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import minarc as m
from optimization import x86_general as x
from optimization import transforms as tr


@unittest.skipUnless(find_spec('iced_x86') and find_spec('unicorn'), 'optional x86 dependencies')
class Integration(unittest.TestCase):
    def test_kernels(self):
        raw = random.Random(32).randbytes(4096)
        ops = x.kernels()
        self.assertEqual(set(ops), set(tr.OPS))
        for op, apply in ops.items():
            self.assertEqual(apply(raw), tr.step(raw, op))
            self.assertEqual(apply(raw[:3]), tr.step(raw[:3], op))

    def test_win_loss_tie(self):
        raw = bytes(range(256))*16 + b'XYZ'
        stats = x.ledger(48)
        result = x.choose(raw, b'\0'+raw, stats, 40)
        self.assertEqual(tr.decode(result,len(raw)), raw)
        self.assertEqual(stats['selected_bytes'], 88+len(result))
        self.assertLess(len(result), len(raw))
        for old in (bytes(len(result)),b'R0'):
            self.assertIs(x.choose(raw, old, x.ledger(0), 40), old)
        with patch.object(tr,'decode',return_value=b'wrong'):
            with self.assertRaises(ValueError):
                x.choose(raw, b'\0'+raw, x.ledger(0), 40)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            def call(*args, isolated=False):
                cmd=[sys.executable]+(['-E','-S'] if isolated else [])+[m.ROOT/'minarc.py',*args,'-j1']
                return json.loads(subprocess.check_output(cmd,cwd=t))
            raw = bytes(range(256))*15
            (d/'src').write_bytes(raw)
            old=call('compress','src','old','--no-auto',isolated=True)
            self.assertNotIn('x86_search',old)
            r=call('compress','src','new','--x86-search')
            audit=r['x86_search']
            self.assertEqual(audit['prior_bytes'],old['output_bytes'])
            self.assertEqual(audit['selected_bytes'],r['output_bytes'])
            self.assertLess(r['output_bytes'],old['output_bytes'])
            self.assertEqual(r['format'],'MNA7')
            self.assertEqual(audit['wins'],1)
            call('decompress','new','dest',isolated=True)
            self.assertEqual((d/'dest').read_bytes(),raw)
            (d/'run').write_bytes(b'A'*512)
            call('compress','run','a')
            call('compress','run','b','--x86-search')
            self.assertEqual((d/'a').read_bytes(),(d/'b').read_bytes())
