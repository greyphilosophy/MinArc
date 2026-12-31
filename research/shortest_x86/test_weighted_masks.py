import unittest
from synth.search import expressions, loop, symbols, solve, verify


class Arithmetic(unittest.TestCase):
    def test_inverse(self):
        for signed in (True, False):
            mode = 'signed' if signed else 'unsigned'
            for k in (1, 3, 5, 9, 15, 25, 27, 45, 81):
                for z in range(256):
                    for end in (0, 1):
                        value = (k*z+185) % 256
                        escaped = bytes([end, z])
                        expected = [(value, end)]
                        self.assertEqual(symbols(escaped, mode, k, 185), expected)
                        if z and (z < 64 or z >= 192 if signed else z < 128):
                            self.assertEqual(symbols(bytes([(z*2+end)%256]), mode, k, 185), expected)

    def test_layout(self):
        for k, r, op in expressions(1):
            code = loop('unsigned', op)
            self.assertEqual(code[-1]+len(code), 256)
            self.assertEqual(code[-6]+len(code)-5, 256)
            self.assertEqual(len(code), 19+len(op))
        self.assertEqual(loop('unsigned', bytes.fromhex('8d40b9')).hex(),
                         '48c12708acd0e87501ac8d40b9880773ef83c708e2ea')

    def test_pins(self):
        for fn in (solve, verify):
            with self.assertRaises(ValueError):
                fn(b'bad')
