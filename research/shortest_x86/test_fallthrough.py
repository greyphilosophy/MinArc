from importlib.util import find_spec
import unittest


@unittest.skipUnless(find_spec('unicorn') and find_spec('iced_x86'),'requires Unicorn 2.1.4 and iced-x86 1.22.0')
class MarkerFree(unittest.TestCase):
    def setUp(self):
        import fallthrough
        self.f=fallthrough

    def test_exhaustion(self):
        a=self.f.demo(b'abc'*12)
        cal=a['calgary']
        self.assertEqual((cal['examined'],cal['lower'],cal['upper']),(65793,3,None))
        self.assertTrue(cal['excluded_through_bound'])
        for row in cal['layers']:
            self.assertEqual(row['unknown'],0)
            self.assertEqual(sum(row['reasons'].values()),256**row['size'])
        self.assertEqual(a['one']['witness'],'91aa')
        self.assertTrue(a['one']['optimal'])
        self.assertEqual(a['one']['examined'],257)
        self.assertEqual(self.f.solve(b'',max_bytes=0,fuel=0)['witness'],'')

    def test_branches(self):
        for code,target,fuel,want in [('eb00',b'',1,'yes'),('eb01',b'',1,'no'),
                ('ebfe',b'',4,'no'),('ebffc0aa',b'\1',3,'yes'),('ebffc0aa',b'\1',2,'no'),
                ('aae2fd',bytes(3),6,'yes'),('aae2fd',bytes(3),5,'no')]:
            with self.subTest(code=code,fuel=fuel):
                self.assertEqual(self.f.execute(bytes.fromhex(code),target,fuel)[0],want)

    def test_repetition(self):
        for op,target,want in [('f3aa',bytes(4097),'yes'),('f2aa',b'1','no'),
                ('f3a4',b'\xf3\xa4','yes'),('f2a4',bytes(3),'no'),
                ('f3ab',bytes(64),'no'),('f3a5',bytes(64),'no'),('f3aa',b'','yes')]:
            code=bytes.fromhex(op)
            self.assertEqual(self.f.short(code,target,1)[0],want)
            self.assertEqual(self.f.execute(code,target,1)[0],want)
        self.assertEqual(self.f.execute(bytes.fromhex('b07ff3aa'),b'\x7f'*5,2)[0],'yes')

    def test_no_privileged_or_native_execution(self):
        for code in ('0f05','c3','f4','ffd0','cd80','0f31'):
            self.assertEqual(self.f.execute(bytes.fromhex(code),b'',2)[0],'no')
        self.assertEqual(self.f.execute(bytes.fromhex('c6072a'),b'*',1)[0],'yes')
        self.assertEqual(self.f.execute(bytes.fromhex('6a2a58aa'),b'*',3)[0],'yes')

    def test_early_stop(self):
        a=self.f.solve(b'\x01',seed=b'\x91\xaa',trials=5)
        self.assertEqual((a['upper'],a['lower']),(2,1))
        self.assertFalse(a['optimal'])
        with self.assertRaises(ValueError):self.f.solve(b'\x02',seed=b'\x91\xaa')

    def test_unbounded_contract(self):
        run=self.f.execute
        # The same PC with a different counter and the same PC with
        # a different private stack must not collapse prematurely.
        self.assertEqual(run(bytes.fromhex('ebfe'),b'X',1,until_repeat=True),('no','cycle'))
        self.assertEqual(run(bytes.fromhex('e2fe'),b'X'*30,20,until_repeat=True),('open','budget'))
        self.assertEqual(run(bytes.fromhex('50ebfd'),b'X',20,until_repeat=True),('open','budget'))
        self.assertEqual(run(bytes.fromhex('91aa'),b'\1',1,until_repeat=True),('open','budget'))
        self.assertEqual(run(bytes.fromhex('91aa'),b'\1',2,until_repeat=True)[0],'yes')
        self.assertEqual(run(bytes.fromhex('aae2fd'),bytes(10),30,until_repeat=True)[0],'yes')
        self.assertEqual(self.f.solve(b'X',max_bytes=1,fuel=0,until_repeat=True)['lower'],1)
