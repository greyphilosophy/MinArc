from importlib.util import find_spec
import itertools
from pathlib import Path
import tempfile
import unittest

import general_x86 as g


class Raw(unittest.TestCase):
    def test_complete_small_layers(self):
        for n in range(3):
            for need in range(4):
                expected=[bytes(p) for p in itertools.product(range(256),repeat=n)
                          if (not need&1 or 195 in p) and
                          (not need&2 or any(x in (164,165,170,171) for x in p))]
                self.assertEqual(g.ways(n,need),len(expected))
                self.assertTrue(all(g.unrank(n,need,i)==p for i,p in enumerate(expected)))

    def test_demo(self):
        a=g.demo()
        self.assertEqual(a['zero']['witness'],'aac3')
        self.assertTrue(a['zero']['optimal'])
        self.assertTrue(a['dword']['optimal'])
        self.assertEqual(a['tape']['witness'],'91aac3')
        self.assertTrue(a['tape']['optimal'])
        self.assertTrue(a['raw']['unresolved_evaluated'])
        self.assertFalse(a['raw']['excluded_through_bound'])

    def test_unresolved_shorter(self):
        a=g.solve(b'\1',max_bytes=3,fuel=4,trials=150000)
        self.assertEqual(a['lower'],2)
        self.assertEqual(a['upper'],3)
        self.assertFalse(a['optimal'])

    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'progress'
            opts=dict(max_bytes=3,fuel=3,tape=True,checkpoint=path)
            a=g.solve(b'\1',trials=10,**opts)
            self.assertEqual(a['evaluated'],10)
            b=g.solve(b'\1',trials=1500,**opts)
            self.assertEqual(b,g.solve(b'\1',max_bytes=3,fuel=3,tape=True,trials=1510))
            opts['fuel']=4
            with self.assertRaises(ValueError):g.solve(b'\1',trials=10,**opts)

    def test_fuel(self):
        for code,target,fuel in [('b0290401aac3',b'*',4),('eb0100aac3',b'\0',3),
                                 ('f3aac3',bytes(4),6),('f3a4c3010203',bytes((1,2,3)),5)]:
            data=bytes.fromhex(code)
            self.assertEqual(g.evaluate(data,target,fuel)[0],'yes')
            self.assertEqual(g.evaluate(data,target,fuel-1)[0],'no')
        self.assertEqual(g.evaluate(bytes.fromhex('ebfec3'),b'',10),('no','cycle'))
        self.assertEqual(g.evaluate(bytes.fromhex('0f05c3'),b'',10)[0],'open')

    @unittest.skipUnless(find_spec('unicorn'),'optional Unicorn')
    def test_emulator(self):
        self.assertEqual(g.evaluate(bytes.fromhex('48abc3'),bytes(8),8)[0],'open')
        for data,target in [('48abc3',bytes(8)),('6a2a58aac3',b'*'),('f7d0aac3',b'\xff')]:
            self.assertEqual(g.evaluate(bytes.fromhex(data),target,8,unicorn=True)[0],'yes')
        self.assertEqual(g.evaluate(bytes.fromhex('0f05c3'),b'',10,unicorn=True)[0],'open')
        code=bytes.fromhex('c6072ac3')
        self.assertEqual(g.evaluate(code,b'*',8,unicorn=True,tape=True)[0],'no')
        self.assertEqual(g.evaluate(code,b'*',8,unicorn=True,tape=False)[0],'yes')

    def test_strict(self):
        profile=g.strict_audit()
        self.assertEqual(profile['first_bytes'],256)
        self.assertEqual(profile['cases'],dict(no_write=176,invalid=22,truncated=42,
            private_push=10,forbidden_io=2,source_outside=2,zero_byte=1,zero_dword=1))
        self.assertEqual(sum(profile['flows'].values()),256)
        a=g.solve(b'\1',max_bytes=3,fuel=3,trials=75000,strict=True)
        self.assertEqual((a['witness'],a['lower'],a['upper']),('91aac3',3,3))
        self.assertTrue(a['optimal'])
        b=g.solve(b'\1',max_bytes=2,fuel=3,trials=512)
        self.assertFalse(b['excluded_through_bound'])
        for target in (b'\x97',bytes(3141622)):
            c=g.solve(target,max_bytes=2,fuel=3,trials=512,strict=True)
            self.assertTrue(c['excluded_through_bound'])
            self.assertEqual(c['unresolved_evaluated'],0)
        for b in (0xaa,0xab):
            target=bytes(1 if b==0xaa else 4)
            self.assertEqual(g.evaluate(bytes((b,195)),target,2,strict=True)[0],'yes')
            self.assertEqual(g.evaluate(bytes((b,195)),target,1,strict=True)[0],'no')

    def test_strict_resume_contract(self):
        with tempfile.TemporaryDirectory() as d:
            opts=dict(max_bytes=2,fuel=8,trials=50,checkpoint=Path(d)/'layer')
            g.solve(b'\1',strict=True,**opts)
            with self.assertRaises(ValueError):g.solve(b'\1',strict=False,**opts)


class UnaryALU(unittest.TestCase):
    def test_unary_exhaustive(self):
        from alu_search import MOV, STORE, RET, OPS, UNARY
        for key in UNARY:
            op = bytes.fromhex(key)
            raw = b"".join(MOV[x]+op+STORE for x in range(256))+RET
            expected = bytes(map(OPS[op],range(256)))
            self.assertEqual(g.evaluate(raw,expected,769)[0], "yes")
            self.assertEqual(g.evaluate(raw,expected,768)[0], "no")
