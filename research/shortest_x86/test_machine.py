import importlib.util
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec('iced_x86'),'install requirements-x86.txt')
class Machine(unittest.TestCase):
    def test_bytes(self):
        from encoding import Encoding, lift, restore
        rng=random.Random(17)
        for i in range(256):
            for n in range(1,16):
                raw=bytes([i])+rng.randbytes(n-1)
                x=Encoding(raw)
                self.assertEqual(Encoding.from_key(x.key),x)
                self.assertEqual(restore(lift(raw,0x400000)),raw)
        for bad in (b'',bytes(16)):
            self.assertRaises(ValueError,Encoding,bad)
        for bad in (0,1,255,512,1<<128):
            self.assertRaises(ValueError,Encoding.from_key,bad)

    def test_forms(self):
        from encoding import Encoding,catalog
        forms=list(catalog())
        self.assertEqual(len(forms),4690)
        self.assertEqual(len({r['id'] for r in forms}),4690)
        self.assertEqual({r['family'] for r in forms},set(range(6)))
        self.assertEqual(Encoding(b'\x55').inspect(),'push rbp')
        self.assertEqual(Encoding(b'\x0f').inspect(),'truncated')
        self.assertEqual(Encoding(b'\x90\x90').inspect(),'trailing')
        self.assertEqual(Encoding(b'\x66'*15).inspect(),'unknown')
        self.assertEqual(Encoding(b'\x66'*14+b'\x90').inspect(),'xchg ax,ax')

    def test_flags(self):
        from machine import shrink
        start='\tandl\t$255, %edi\n'
        kill='\tcmpl\t$4, %eax\n'
        self.assertEqual(shrink(start+kill),('\tmovzbl\t%dil, %edi\n'+kill,1))
        for gap in ('\tje .L1\n','\tadcq %rax, %rax\n','.L1:\n','\tcall func\n',
                    '\tcmove %eax, %edi\n','\tpushfq\n'):
            self.assertEqual(shrink(start+gap+kill)[1],0)
        self.assertEqual(shrink(start)[1],0)

    def test_cli(self):
        from standalone import ROOT
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)
            raw=work/'raw'
            raw.write_bytes(b'abcd'*1024)
            subprocess.run([sys.executable,ROOT/'standalone.py','--x86','--lift',
                            work/'ir',raw,work/'restore'],check=True,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
            self.assertEqual(subprocess.check_output([work/'restore']),raw.read_bytes())
            self.assertEqual(len(list((work/'ir').glob('*.json'))),4)
