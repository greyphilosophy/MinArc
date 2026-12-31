"""Exact entropy-byte tests for progressive scans and screen contexts."""
import struct
import unittest
import tempfile
import subprocess
from pathlib import Path

import minarc as m
from test_image_models import bitmap


def progressive(w=64, h=32, restart=True):
    # Synthetic grayscale SOF2. The first AC band sends a signed one then
    # EOB. The last scan emits an EOB and one correction per block.
    def segment(tag, payload):
        return bytes([255,tag])+struct.pack('>H',len(payload)+2)+payload
    def entropy(bits):
        n = (-len(bits))%8
        s = bits+'1'*n
        return int(s,2).to_bytes(len(s)//8,'big').replace(b'\xff',b'\xff\x00')
    count=((w+7)//8)*((h+7)//8)
    interval=5 if restart else count
    def scan(start,end,approx,decisions):
        value = segment(218,bytes((1,1,0,start,end,approx)))
        for base in range(0,count,interval):
            if base:
                value+=bytes([255,208+(base//interval-1)%8])
            value+=entropy(''.join(decisions(i) for i in range(base,min(count,base+interval))))
        return value
    dc=bytes([0,1])+bytes(15)+bytes([0])
    ac=bytes([16,1,1])+bytes(14)+bytes([1,0])
    return (b'\xff\xd8'+segment(225,b'Exif\0\0'+b'\xff\xc0'*256)
            +segment(219,b'\0'+bytes([1])*64)
            +segment(194,struct.pack('>BHHBBBB',8,h,w,1,1,17,0))
            +segment(196,dc+ac)+(segment(221,b'\0\5') if restart else b'')
            +scan(0,0,1,lambda i:'0')
            +scan(1,63,1,lambda i:'0'+str(i%2)+'10')
            +segment(254,b'opaque comment between scans')
            +scan(0,0,16,lambda i:'1')
            +scan(1,63,16,lambda i:'10'+str(i%2))
            +b'\xff\xd9')


class Refinement(unittest.TestCase):
    def call(self, data, write):
        with tempfile.TemporaryDirectory() as work:
            src=Path(work)/'input'
            src.write_bytes(data)
            tool,operation=('joint','i') if write else ('joint_read','d')
            return subprocess.run([m.CORE/tool,operation,src],input=b'',capture_output=True)

    def test_scans(self):
        for raw in (progressive(),progressive(125,37,False)):
            trial=self.call(raw,True)
            self.assertEqual(trial.returncode,0,trial.stderr)
            self.assertIn(b'image 28 ',trial.stderr)
            self.assertEqual(trial.stdout[22],28)
            self.assertEqual(self.call(trial.stdout,False).stdout,raw)
            for bad in [trial.stdout[:-2],trial.stdout+b'!',trial.stdout[:22]+b'\x1f'+trial.stdout[23:]]:
                self.assertNotEqual(self.call(bad,False).returncode,0)

    def test_decline(self):
        raw=progressive()
        for bad in (raw[:-1],raw+b'extra',raw.replace(b'\xff\xd0',b'\xff\xd5',1),
                    raw.replace(b'\x01\x3f\x10',b'\x01\x3f\x20'),
                    raw.replace(b'\xff\xc2',b'\xff\xca',1)):
            trial=self.call(bad,True)
            self.assertEqual(trial.returncode,0,trial.stderr)
            self.assertEqual(trial.stdout,b'')

    def test_screen(self):
        for depth in (8,24,32):
            src=bytearray(bitmap(67,-39,depth))
            off=struct.unpack_from('<I',src,10)[0]
            src[off:off+4096 if depth>8 else off+1024]=bytes(4096 if depth>8 else 1024)
            trial=self.call(src,True)
            self.assertEqual(trial.returncode,0,trial.stderr)
            self.assertIn(b'image 29 ',trial.stderr)
            if depth>8:
                self.assertIn(b'image 30 ',trial.stderr)
            self.assertEqual(self.call(trial.stdout,False).stdout,src)
