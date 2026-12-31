import json
from io import BytesIO
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from optimization import walsh


def correlated(n=8192):
    # A noncontiguous projection of one byte determines the next class.
    rng=random.Random(31)
    state=0
    out=bytearray()
    for _ in range(n):
        state=(rng.randrange(256)&0x7f) | (((state&0xe8).bit_count()&1)<<7)
        out.append(state)
    return bytes(out)


class Walsh(unittest.TestCase):
    def test_codec(self):
        for raw in [b'q',b'x'*2000,bytes(range(256))*8,correlated(),random.Random(11).randbytes(1031)]:
            stats={}
            packet=walsh.encode(raw,stats=stats)
            self.assertEqual(walsh.decode(packet,len(raw)),raw)
            self.assertEqual(packet,walsh.encode(raw,hint=stats['mask']))
            for bad in (packet[:-1],packet+b'x',b'\0'+packet[1:]):
                with self.assertRaises(ValueError):
                    walsh.decode(bad,len(raw))
        self.assertEqual(walsh.propose(correlated())[1],0xe8)

    def test_price(self):
        raw=correlated()
        packet=walsh.encode(raw)
        self.assertLess(len(packet)+48,len(raw))
        for n in (1,len(packet)+48,len(raw)):
            selected,info=walsh.offer(raw,n)
            self.assertEqual(info['selected_bytes'],min(n,len(packet)+48))
            self.assertEqual(selected is not None,n>len(packet)+48)

    def test_framing(self):
        raw=correlated(256)
        blob,_=walsh.offer(raw,4096)
        size=walsh.HEADER.size
        def restore(b):
            return walsh.restore(b[:size], BytesIO(b[size:]))
        self.assertEqual(restore(blob),raw)
        for bad in (blob[:-1], blob+b'x', blob[:16]+bytes(32)+blob[size:],
                    blob[:4]+(walsh.LIMIT+1).to_bytes(8,'little')+blob[12:]):
            with self.assertRaises(ValueError):
                restore(bad)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def call(*args):
                return json.loads(subprocess.check_output([sys.executable,
                    str(Path(__file__).resolve().parent/'minarc.py'),*args,'-j1'],cwd=root))
            for name,data in [('signal',correlated()),('run',b'A'*512),('noise',random.Random(42).randbytes(8192))]:
                (root/name).write_bytes(data)
                before=call('compress',name,name+'.old')
                after=call('compress',name,name+'.new','--walsh')
                self.assertEqual(after['auto']['selected_bytes'],before['output_bytes'])
                self.assertEqual(after['walsh']['prior_bytes'],before['output_bytes'])
                self.assertEqual(after['walsh']['selected_bytes'],after['output_bytes'])
                self.assertLessEqual(after['output_bytes'],before['output_bytes'])
                if name in ('signal','run'):
                    self.assertEqual(after['format'],'MNW1')
                else:
                    self.assertEqual((root/(name+'.old')).read_bytes(),(root/(name+'.new')).read_bytes())
                call('decompress',name+'.new',name+'.restored')
                self.assertEqual((root/(name+'.restored')).read_bytes(),data)
            manual=call('compress','signal','manual','--no-auto','--walsh')
            self.assertNotIn('auto',manual)
            self.assertEqual(manual['format'],'MNW1')
            self.assertEqual((root/'manual').read_bytes(),(root/'signal.new').read_bytes())
