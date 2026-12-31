"""All native offers pass their inverse before the encoder reports a price."""
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from minarc import CORE
from test_image_models import bitmap


def color_jpeg(progressive=False, sampling=(0x11, 0x11, 0x11)):
    def marker(tag, data):
        return bytes([255, tag])+struct.pack('>H', len(data)+2)+data

    def entropy(bits):
        bits += '1'*(-len(bits) % 8)
        return int(bits, 2).to_bytes(len(bits)//8, 'big').replace(b'\xff', b'\xff\0')

    # One DC symbol (zero). AC symbols are +/−1 followed by end of block.
    dc = bytes([0, 1])+bytes(16)
    ac = bytes([16, 1, 1])+bytes(14)+bytes([1, 0])
    h = max(s >> 4 for s in sampling)
    v = max(s & 15 for s in sampling)
    components = b''.join(bytes([i+1, s, 0]) for i, s in enumerate(sampling))
    frame = struct.pack('>BHHB', 8, 64, 64, 3)+components
    src = (b'\xff\xd8'+marker(219, bytes([0])+bytes([1])*64)
           +marker(194 if progressive else 192, frame)+marker(196, dc+ac))
    blocks = [64*(s >> 4)*(s & 15)//(h*v) for s in sampling]
    header = bytes([3, 1, 0, 2, 0, 3, 0, 0, 0 if progressive else 63, 0])
    src += marker(218, header)
    if progressive:
        src += entropy('0'*sum(blocks))
        for i, count in enumerate(blocks):
            src += marker(218, bytes([1, i+1, 0, 1, 63, 0]))
            src += entropy(''.join('0'+str(j % 2)+'10' for j in range(count)))
    else:
        src += entropy(''.join('00'+str(j % 2)+'10' for j in range(sum(blocks))))
    return src+b'\xff\xd9'


class ColorChannels(unittest.TestCase):
    def check_modes(self, raw, expected):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'raw'
            path.write_bytes(raw)
            enc = subprocess.run([CORE/'joint','i',path],input=b'',capture_output=True,check=True)
            self.assertNotIn(b'image declined',enc.stderr)
            offers = [list(map(int,line.split()[1:])) for line in enc.stderr.splitlines()
                      if line.startswith(b'image ')]
            self.assertEqual([mode for mode,*_ in offers if mode>30],expected)
            self.assertTrue(offers)
            for _,price,side,bits in offers:
                self.assertEqual(price,31+side+bits)
            if enc.stdout:
                self.assertEqual(len(enc.stdout),min(o[1] for o in offers))
                packet = Path(td)/'packet'
                packet.write_bytes(enc.stdout)
                dec = subprocess.run([CORE/'joint_read','d',packet],capture_output=True,check=True)
                self.assertEqual(dec.stdout,raw)

    def test_chroma_grids(self):
        for sampling in [(17,17,17), (34,17,17), (33,33,17)]:
            with self.subTest(sampling=sampling):
                self.check_modes(color_jpeg(False,sampling),[31,32,33] if sampling[1]==17 else [])
                self.check_modes(color_jpeg(True,sampling),[34,35] if sampling[0]==17 else [])

    def test_plane_boundaries(self):
        for w,h in [(31,-19),(1,43),(27,1)]:
            raw = bytearray(bitmap(w,h))
            off = int.from_bytes(raw[10:14],'little')
            for j in range(off,len(raw)-7):
                raw[j]=(j*73+j//5)%256
            self.check_modes(raw,[37,38,39,40])

    def test_short_palette(self):
        # Preserve index identities even with repeated RGB values.
        raw=bytearray(bitmap(63,-15,8))
        self.check_modes(raw,[36])
        del raw[54+64:54+1024]
        struct.pack_into('<I',raw,2,len(raw))
        struct.pack_into('<I',raw,10,54+64+3)
        struct.pack_into('<I',raw,46,16)
        for j in range(54+64+3,len(raw)-7):
            raw[j] &= 15
        self.check_modes(raw,[])
