import itertools
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import minarc
from . import splice as s


class SpliceTests(unittest.TestCase):
    def test_optimum(self):
        for n in range(1, 9):
            for letters in itertools.product(b'Qz!', repeat=n):
                data = bytes(letters)
                expected = min(s.price(n, i, len(set(data[:i]))) for i in range(1,n+1))
                self.assertEqual(s.plan(data)[0], expected)

    def test_all_widths(self):
        for k in (1,2,3,5,9,17,33,65,128):
            data = (bytes(range(k))*8193)[:8193] + bytes(range(256))
            prior = b'\0'+data
            packed = s.choose(data, prior)
            self.assertLess(len(packed),len(prior))
            self.assertEqual(s.decode(packed,len(data)),data)
            self.assertIs(s.choose(data,packed),packed)
        noise = bytes(range(256))*8
        self.assertEqual(s.choose(noise,b'\0'+noise),b'\0'+noise)

    def test_malformed(self):
        h = s.HEADER.pack(b'A',3,3)
        for packet in (b'A', h+b'abc', h+b'abc\xff', h+b'abc\x03',
                       h+b'aac\x00', h+b'abc\x00z', h+b'abc\x80'):
            with self.assertRaises(ValueError):
                s.decode(packet,3)

    def test_mixed_archive(self):
        data = b'Qz'*524288 + b'final'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'in').write_bytes(data)
            with patch.object(minarc,'member',lambda raw,_: b'\0'+raw):
                fmt=minarc.pack(d/'in',d/'arc',d,1<<20,(),splice=True)
            self.assertEqual(fmt,'MNA8')
            minarc.recover(d/'arc',d/'out',d,())
            self.assertEqual((d/'out').read_bytes(),data)
