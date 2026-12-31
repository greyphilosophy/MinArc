import random
import unittest
from . import generators as c


class Causal(unittest.TestCase):
    def test_history(self):
        a = random.Random(7).randbytes(8192)
        for kind in (1,2,3,4,5):
            with self.assertRaises(ValueError):
                c.predict(kind,b'',32,b'')
        self.assertEqual(c.predict(1,a,16384,b''),a+a)

    def test_shared(self):
        a = random.Random(3).randbytes(8192)
        b = random.Random(5).randbytes(8192)
        z = random.Random(7).randbytes(8192)
        history = a+b+z
        expected = bytes((x&y)|(y&w)|(x&w) for x,y,w in zip(a,b,z))
        self.assertEqual(c.predict(3,history,8192,b''),expected)
        wire, proof = c.encode_page(history,expected*4)
        self.assertLess(len(wire),10)
        self.assertEqual(c.decode_page(history,wire,32768),expected*4)
        self.assertEqual(proof['minimum'],len(wire))

    def test_boundaries(self):
        history = random.Random(4).randbytes(32768)
        for n in (1,2,7,8191,8193,27001,65536):
            page = random.Random(n).randbytes(n)
            body, proof = c.encode_page(history,page)
            self.assertEqual(c.decode_page(history,body,n),page)
            d = proof['potential']
            self.assertEqual(d[-1],len(body))
            self.assertTrue(all(d[i]+p>=d[j] for i,j,k,p in proof['prices']))
            for bad in (body[:-1],body+b'x',b'\xff\0\0'):
                with self.assertRaises(ValueError):
                    c.decode_page(history,bad,n)

    def test_all_predictors(self):
        history = random.Random(9).randbytes(32768)
        for k in range(len(c.NAMES)):
            seed = bytes(range(c.SEEDS[k]))
            expected = c.predict(k,history,8111,seed)
            packet = c.HEADER.pack(k,0)+seed
            self.assertEqual(c.decode_page(history,packet,len(expected)),expected)
            if c.HISTORY[k]:
                with self.assertRaises(ValueError):
                    c.decode_page(b'',packet,len(expected))

    def test_archive(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        import minarc as m
        raw = random.Random(21).randbytes(65536)
        raw += raw[-8192:]*8
        with TemporaryDirectory() as t:
            d = Path(t)
            src,wire,out = (d/k for k in ('src','wire','out'))
            src.write_bytes(raw)
            stats = {}
            with patch.object(m,'member',return_value=b'\0'+raw):
                self.assertEqual(m.pack(src,wire,d,m.MIB,(),stats=stats,causal=True),'MNA6')
            self.assertEqual(stats['generators']['selected_bytes'],wire.stat().st_size)
            self.assertGreater(stats['generators']['promoted'],0)
            m.recover(wire,out,d,())
            self.assertEqual(out.read_bytes(),raw)

    def test_cli_loss(self):
        import json, subprocess, sys, tempfile
        from pathlib import Path
        import minarc as m
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d/'src').write_bytes(b'x'*8192)
            cmd = [sys.executable,m.ROOT/'minarc.py','compress','src']
            subprocess.check_output(cmd+['old'],cwd=d)
            result = json.loads(subprocess.check_output(cmd+['new','--generators'],cwd=d))
            self.assertEqual(result['generators']['wins'],0)
            self.assertEqual((d/'old').read_bytes(),(d/'new').read_bytes())
