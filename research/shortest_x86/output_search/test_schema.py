import unittest
from schema_search import infer, encode, restore


def fixture():
    out = b'outside\n'
    for i in range(20):
        body = b'Rows = '+str(i+1).encode()+b'\n\n'+b'alpha\n'*(i+1)
        out += b'Frame '+str(len(body)).encode()+b'\n'+body
    return out+b'trailer'


class SchemaTest(unittest.TestCase):
    def test_infer(self):
        data = fixture()
        rule = infer(data)
        self.assertEqual((rule.prefix, rule.inner, len(rule.records)), (b'Frame ', b'Rows = ', 20))
        for mode in ('digits', 'headers', 'counts'):
            packet, spec = encode(data, rule, mode)
            self.assertEqual(restore(packet, spec), data)

    def test_literal_exception(self):
        data = fixture().replace(b'Rows = 3\n', b'Rows = 7\n', 1)
        packet, spec = encode(data, infer(data), 'counts')
        self.assertEqual(spec.hits, 19)
        self.assertIn(b'Rows = 7\n', packet)
        self.assertEqual(restore(packet, spec), data)

    def test_fallback(self):
        for data in (b'', b'X 0001\na'*10, b'X 99999999\n'*7, b'X 0\n'*3):
            self.assertIsNone(infer(data))
        data = (b'Size: 257\n'+bytes(range(256))+b'\n')*6
        rule = infer(data)
        self.assertEqual(len(rule.records), 6)
        self.assertIsNone(encode(data, rule, 'headers'))

    def test_empty_frames(self):
        data = b'X 0\n'*8
        packet, spec = encode(data, infer(data), 'headers')
        self.assertEqual(restore(packet, spec), data)

    def test_native(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from predict import build
        from schema_search import reader
        data = fixture().replace(b'Frame ', b'Q"\\: ')
        rule = infer(data)
        self.assertEqual(rule.bias, -1)
        for mode in ('digits', 'headers', 'counts'):
            packet, spec = encode(data, rule, mode)
            with TemporaryDirectory() as tmp:
                folder = Path(tmp)
                code = ('#define enrich(h,i,a) ((void)0)\n#ifndef ENCODE\n'
                        'static void restore(void) {'+reader(spec)+'}\n#endif\n')
                (folder/'residual.h').write_text(code)
                _, row = build(folder, data, packet, 0, False,
                               definitions=['-DRESIDUAL','-I.'])
                self.assertEqual(row['bytes'], row['packet']+row['overhead'])

    def test_pricing(self):
        from distant import choose
        old = dict(bytes=200)
        for n in (199, 200, 201):
            new = dict(bytes=n)
            self.assertIs(choose([old, new]), new if n < 200 else old)

    def test_variable_schema_properties(self):
        import random
        rng = random.Random(343)
        for k in range(60):
            label = f'Block_{k}: '.encode()
            bias = rng.randrange(-2, 12)
            data = bytearray(b'\xff')
            for j in range(12):
                count = rng.randrange(4, 80)
                value = count + bias + (j % 5 == 0)
                body = f'Items={value}\n'.encode() + b'z\n'*count
                data.extend(label+str(len(body)).encode()+b'\n'+body)
            original = bytes(data)+b'\x00'
            rule = infer(original)
            self.assertEqual((rule.prefix, rule.bias), (label, bias))
            packet, spec = encode(original, rule, 'counts')
            self.assertEqual(spec.hits, 9)
            self.assertEqual(restore(packet, spec), original)

    def test_reject_invalid_prices(self):
        from schema_check import check
        from search import digest
        data = b'check'
        row = dict(sha=digest(b'image'), bytes=55, packet=50, overhead=6, plan='control',
                   output=digest(data), source=len(data))
        report = dict(target=digest(data), specs={}, rows=[row], best='control')
        with self.assertRaisesRegex(ValueError, "invalid witness"):
            check(report, data, None)
        report['best'] = 'counts'
        with self.assertRaisesRegex(ValueError, 'selection'):
            check(report, data, None)
