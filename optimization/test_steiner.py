import random
import unittest
from . import steiner as s


def noisy():
    rng = random.Random(17)
    seed = rng.randbytes(8192)
    return b''.join(bytes(b ^ (1 if rng.randrange(16)==0 else 0) for b in seed)
                    for _ in range(8))


class Steiner(unittest.TestCase):
    def test_share(self):
        data = noisy()
        packet, row = s.solve(data)
        self.assertLess(len(packet), row['tree'])
        self.assertTrue(row['hub'])
        self.assertEqual(s.read(packet,len(data)),data)
        self.assertEqual(packet,s.solve(data,prune=False)[0])

    def test_meet(self):
        src = random.Random(23).randbytes(256)
        target = s.move(src,3)
        self.assertEqual(s.meet(src,target),3)
        self.assertEqual(s.move(target,3),src)
        self.assertIsNone(s.meet(src,src[:-1]+b'\x00\xff'))

    def test_recursive(self):
        a = random.Random(7).randbytes(256)
        data = a*4
        code = s.edge(data)
        self.assertLess(len(code),300)
        self.assertEqual(s.restore(code,len(data)),data)
        for broken in [code+b'x',code[:-1],b'',b'\xff']:
            with self.assertRaises(ValueError):
                s.restore(broken,len(data))

    def test_schedules(self):
        for n in (1,2,9,127,129,4097,8192,65535):
            data = random.Random(n).randbytes(n)
            packet, row = s.solve(data)
            self.assertEqual(s.read(packet,n),data)
            self.assertEqual(packet,s.solve(data,prune=False)[0])
            for bad in (packet+b'x',packet[:-1],b''):
                with self.assertRaises(ValueError):
                    s.read(bad,n)

    def test_general(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import minarc as m
        data = noisy()
        with TemporaryDirectory() as folder:
            d = Path(folder)
            src, dst, out = (d/name for name in ('src','dst','out'))
            src.write_bytes(data)
            stats = {}
            with patch.object(m,'member',return_value=b'\0'+data):
                m.pack(src,dst,d,m.MIB,(),stats=stats,steiner=True)
            trial = stats['reconstruction']
            self.assertEqual(dst.stat().st_size,trial['candidate_bytes'])
            self.assertEqual(dst.read_bytes()[88:90],b'G\3')
            self.assertEqual(trial['wins'],1)
            self.assertGreater(trial['plans'][0]['uses'],1)
            m.recover(dst,out,d,())
            self.assertEqual(data,out.read_bytes())
            for old in (dst.read_bytes()[88:],b'R0'):
                with patch.object(m,'member',return_value=old):
                    self.assertEqual(m.pack(src,dst,d,m.MIB,(),steiner=True),'MNA1')
                self.assertEqual(dst.read_bytes()[88:],old)

    def test_invalid_hub(self):
        for bad in [s.record(0,s.HUB,b'\0'),s.record(0,0,b'\0'),
                    s.record(s.HUB,s.ROOT,b'\0x')*2]:
            with self.assertRaises(ValueError):
                s.read(bad,1)

    def test_cli(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        from tempfile import TemporaryDirectory
        import minarc as m
        with TemporaryDirectory() as folder:
            d = Path(folder)
            src = d/'src'
            src.write_bytes(b'abcd'*16)
            cmd = [sys.executable,m.ROOT/'minarc.py']
            report = json.loads(subprocess.check_output(
                cmd+['compress',src,d/'wire','--steiner']))
            graph = report['reconstruction']
            self.assertEqual(report['auto']['selected_bytes'],graph['prior_bytes'])
            self.assertEqual(report['output_bytes'],min(graph['prior_bytes'],graph['candidate_bytes']))
            subprocess.check_output(cmd+['decompress',d/'wire',d/'dest'])
            self.assertEqual((d/'dest').read_bytes(),src.read_bytes())
