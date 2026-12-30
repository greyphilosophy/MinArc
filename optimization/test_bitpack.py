"""Independent price, partial-observation and wire checks for bitpack."""
import itertools
import random
import unittest

from . import bitpack as bp


def oracle(sample, n):
    prices = []
    for k in range(9):
        low = (n*k+7)//8
        count = sum(x >= 2**k for x in sample)
        if count:
            prices.extend([(low+(n+7)//8+count, k, 1), (low+2+3*count, k, 2)])
        else:
            prices.append((low, k, 0))
    return min(prices)


def reference(data, k, mode):
    value = sum((x % (2**k)) << (i*k) for i, x in enumerate(data))
    low = value.to_bytes((len(data)*k+7)//8, 'little')
    pairs = [(i, x >> k) for i, x in enumerate(data) if x >> k]
    if not mode:
        return low
    if mode == 1:
        bitmap = sum(1 << i for i, _ in pairs)
        return low + bitmap.to_bytes((len(data)+7)//8, 'little') + bytes(x for _, x in pairs)
    return (low + len(pairs).to_bytes(2,'little') +
            b''.join(i.to_bytes(2,'little')+bytes([x]) for i, x in pairs))


class BitpackTests(unittest.TestCase):
    def check_page(self, raw):
        price, k, mode = oracle(raw, len(raw))
        self.assertEqual(bp.quote(raw, len(raw)), (price, k, mode))
        control, body = bp.pack(raw)
        self.assertEqual(control, k | mode << 6)
        self.assertEqual(len(body), price)
        self.assertEqual(body, reference(raw, k, mode))
        data = memoryview(body+b'next page')
        for depth in range(4):
            self.assertEqual(bp.unpack(control | (depth << 4), data, len(raw)), (raw, price))
        return mode

    def test_oracle(self):
        for n in range(1,5):
            for values in itertools.product((0,1,15,16,127,128,255), repeat=n):
                self.check_page(bytes(values))
        rng = random.Random(591)
        modes = set()
        for n in (7,8,9,15,31,32,33,256,1025,4095,4096):
            for k in range(9):
                data = bytearray(x >> (8-k) for x in rng.randbytes(n))
                for count in (0, 1, n//8):
                    for j in rng.sample(range(n),count):
                        data[j] = 255
                    modes.add(self.check_page(bytes(data)))
        self.assertEqual(modes, {0,1,2})

    def test_partial_page_prices(self):
        rng = random.Random(260)
        for n in (1,5,9,23,80,129,256,512,1024,4096):
            for k in range(9):
                data = bytearray(x >> (8-k) for x in rng.randbytes(n))
                data[:n//16] = rng.randbytes(n//16)
                rng.shuffle(data)
                floor = 0
                for size in sorted({0,n//128,n//16,n//8,n//2,n-1,n}):
                    sample = bytes(data[:size])
                    bound = bp.quote(sample,n)
                    self.assertEqual(bound,oracle(sample,n))
                    self.assertGreaterEqual(bound[0], floor)
                    # An all-zero completion attains this lower bound.
                    self.assertEqual(bound,bp.quote(sample+bytes(n-size),n))
                    floor = bound[0]

    def test_wire(self):
        # Non-byte aligned low fields, exceptions at both page boundaries.
        for k in range(8):
            raw = bytes([255,0,1,0,0,0,0,0,0,254])
            for mode in (1,2):
                body = reference(raw,k,mode)
                control = k | mode << 6
                self.assertEqual(bp.unpack(control,body,len(raw)), (raw,len(body)))
                for m in range(len(body)):
                    with self.assertRaises(ValueError):
                        bp.unpack(control,body[:m],len(raw))
        self.assertEqual(bp.unpack(2, b'\xe4',4), (bytes(range(4)),1))
        self.assertEqual(bp.unpack(0, b'',4096), (bytes(4096),0))
        self.assertEqual(bp.unpack(64, b'\x85abc',8), (b'a\0b\0\0\0\0c',4))

    def test_invalid(self):
        for n in (0,4097):
            with self.assertRaises(ValueError):
                bp.pack(bytes(n))
            with self.assertRaises(ValueError):
                bp.unpack(0,b'',n)
        with self.assertRaises(ValueError):
            bp.quote(b'ab',1)
        for control in (-1,9,15,72,136,192,255,256):
            with self.assertRaises(ValueError):
                bp.unpack(control,b'abcdef',1)
        for control, body in (
            (1, b'\x08'),                       # high padding
            (8, b'ab'),                         # short literal
            (64, b'\x00'),                      # empty bitmap
            (64, b'\x08a'),                     # bit beyond page
            (64, b'\x01\0'),                    # zero exception
            (65, b'\0\x02\x80'),                # high byte overflow
            (128, b'\0\0'),                     # empty sparse list
            (128, b'\x01\0\x03\0a'),            # out of range
            (128, b'\x02\0\x01\0a\x01\0b'),     # duplicate
            (128, b'\x02\0\x02\0a\x01\0b'),     # decreasing
            (128, b'\x01\0\x02\0\0'),           # zero exception
            (129, b'\0\x01\0\0\0\x80'),         # high byte overflow
        ):
            with self.assertRaises(ValueError):
                bp.unpack(control,body,3)


if __name__ == '__main__':
    unittest.main()
