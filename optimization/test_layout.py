import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import minarc
from . import layout as l


class LayoutTests(unittest.TestCase):
    def test_numeric(self):
        for a in range(1,l.MAXIMUM+1):
            self.assertEqual(l.number(l.word(a)),a)
            self.assertEqual(l.number(l.word(-a)),-a)
        words = [0,0xffffffff,l.TAG,l.TAG+1,l.TAG+4*l.MAXIMUM,
                 l.word(1),l.word(-1),l.word(l.MAXIMUM),l.word(-l.MAXIMUM)]
        for d in (1,2):
            x = b''.join(l.WORD.pack(v) for v in words)
            x += random.Random(42).randbytes(10007)
            self.assertEqual(l.numeric(l.numeric(x,d,False),d,True),x)

    def test_layout(self):
        p = [['then',['rows',4],['spatial',4]],['lanes',3],
             ['split',3,['reverse'],['repeat',3,['numeric',2]]]]
        x = random.Random(1).randbytes(55)
        for order in ([2,0,1],[1,2,0],[2,1,0]):
            wire = l.encode_plan([24,12,19],order,p)
            plan,pos = l.parse(wire,len(x))
            self.assertEqual(pos,len(wire))
            self.assertEqual(l.apply(l.apply(x,plan),plan,True),x)
            for i in range(pos):
                with self.assertRaises(ValueError):
                    l.parse(wire[:i],len(x))
        self.assertEqual(l.run(b'abcdef',['rows',2]),b'efcdab')

    def test_generate(self):
        pair = ['choice',['id'],['reverse']]
        spec = dict(lengths=[64],plans=[dict(order=[0],trees=[['then',pair,pair]])])
        self.assertEqual(len(l.programs(l.generate(spec),64)),4)
        spec['plans'][0]['trees'] = [pair]*7
        with self.assertRaises(ValueError):
            l.generate(spec)

    def test_malformed(self):
        for p in (['rows',5],['lanes',3],['split',64,['id'],['id']],
                  ['numeric',0],['numeric',3],['repeat',65,['id']],
                  ['repeat',9,['repeat',9,['id']]],['spatial',80]):
            with self.assertRaises(ValueError):
                l.encode_plan([64],[0],[p])
        with self.assertRaises(ValueError):
            l.encode_plan([4,8],[0,0],[['id'],['id']])
        with self.assertRaises(ValueError):
            l.parse(b'X\0'+l.U32.pack(12)+b'\0\xff',12)
        with self.assertRaises(ValueError):
            l.recover(b'X\0'+l.U32.pack(12)+b'\0\0',12,lambda _:bytes(12))

    def test_strict(self):
        self.assertEqual(l.choose(b'123',[b'abc',b'longer']),(b'123',-1))
        self.assertEqual(l.choose(b'123',[b'abc',b'jk',b'ab']),(b'jk',1))

    def test_cli(self):
        with TemporaryDirectory() as td:
            d = Path(td)
            src,arc,out,plan = (d/k for k in ['in','archive','out','plan'])
            x = bytes([1])*40+bytes([2])*40
            src.write_bytes(x)
            plan.write_text(json.dumps(dict(lengths=[40,40],plans=[
                dict(order=[1,0],trees=[['id'],['reverse']])])))
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable,minarc.__file__,*args,'-j','1']))
            report = cli('compress',src,arc,'--expand',plan)
            self.assertEqual(report['format'],'MNX1')
            self.assertEqual(report['output_bytes'],report['expansion']['selected_bytes'])
            plan.unlink()
            cli('decompress',arc,out)
            self.assertEqual(out.read_bytes(),x)
