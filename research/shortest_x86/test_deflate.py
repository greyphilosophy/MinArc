import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

import standalone as s


def raw(data, strategy=0, level=9):
    z = zlib.compressobj(level, zlib.DEFLATED, -15, 8, strategy)
    return z.compress(data)+z.flush()


class Deflate(unittest.TestCase):
    def run_packet(self, stream, expected):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'restore'
            s.write(path, s.image(stream))
            p = subprocess.run([path], env={}, cwd=d, capture_output=True, timeout=5)
            if expected is None:
                self.assertNotEqual(p.returncode, 0)
            else:
                self.assertEqual(p.returncode, 0)
                self.assertEqual(p.stdout, expected)

    def test_blocks(self):
        data = bytes(range(256))*1024
        for kind, stream in enumerate([raw(data,level=0),raw(data,zlib.Z_FIXED),raw(data)]):
            self.assertEqual(stream[0]>>1 & 3, kind)
            self.run_packet(stream, data)

    def test_multiblock(self):
        import random
        rng = random.Random(411)
        for strategy in [0,zlib.Z_FILTERED,zlib.Z_RLE,zlib.Z_HUFFMAN_ONLY,zlib.Z_FIXED]:
            z = zlib.compressobj(6,zlib.DEFLATED,-15,8,strategy)
            x = rng.randbytes(27000)
            y = x + b'abc'*50000 + rng.randbytes(800)
            stream = z.compress(x)+z.flush(zlib.Z_SYNC_FLUSH)+z.compress(y)+z.flush()
            self.run_packet(stream,x+y)
        self.run_packet(b'\x03\x00',b'')

    def test_invalid(self):
        for bad in [b'',b'\x07',b'\x01\0\0\0\0',b'\x03\0x',b'\x03\x02\0',
                    b'\x05'+bytes(12),raw(b'AB'*20000)[:-1]]:
            self.run_packet(bad,None)

    def test_selection(self):
        import random
        for name,data in [('literal',b''),('literal',random.Random(23).randbytes(1024)),
                          ('period',b'abc'*20000+b'ab'),('deflate',bytes(range(251))*50+b'!')]:
            blob,r = s.choose(data)
            self.assertEqual(name,r['selected'])
            self.assertLessEqual(len(blob),min(r['literal_elf'],r['deflate_elf']))
            with tempfile.TemporaryDirectory() as d:
                path = Path(d)/'restore'
                s.write(path,blob)
                self.assertEqual(subprocess.check_output([path],env={},timeout=5),data)
                with self.assertRaises(FileExistsError):
                    s.write(path,blob)

    def test_empty_distance_alphabet(self):
        # One dynamic block. Code lengths 0 and 1 have one-bit codes.
        # Literal A and EOB only. No matches, so no distance codes.
        bits = []
        def put(value,n):
            bits.extend((value>>i)&1 for i in range(n))
        put(5,3)
        put(0,5)
        put(0,5)
        put(14,4)
        for i in range(18):
            put(int(i in (3,17)),3)
        for i in range(258):
            put(int(i in (65,256)),1)
        put(2,2)
        stream = sum(b<<i for i,b in enumerate(bits)).to_bytes((len(bits)+7)//8,'little')
        self.assertEqual(zlib.decompress(stream,-15), b'A')
        self.run_packet(stream,b'A')

    def test_maximum_distance(self):
        # A full 32 KiB stored block, then a fixed block with length 258
        # at distance 32768, then EOB. Check history across the flush.
        history = bytes(range(256))*128
        bits = '110'+'11000101'+'11101'+'1'*13+'0000000'
        suffix = int(bits[::-1],2).to_bytes((len(bits)+7)//8,'little')
        stream = b'\0\0\x80\xff\x7f'+history+suffix
        expected = history+history[:258]
        self.assertEqual(zlib.decompress(stream,-15),expected)
        self.run_packet(stream,expected)
