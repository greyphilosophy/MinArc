"""Arithmetic model, MDL search, CPU fallback and optional device checks."""
import json
import random
import struct
import zlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

import minarc as arc
from optimization import gpu, neural_range as ar


class GPU(unittest.TestCase):
    def test_predictor(self):
        try:
            import numpy
        except ImportError:
            self.skipTest('NumPy reference unavailable')
        data = b'ab'*8192
        packet,info = gpu.search(data,65)
        self.assertEqual(ar.decode(packet,len(data)),data)
        self.assertEqual(len(packet),min(t['packet_bytes'] for t in info['trials']))
        self.assertEqual(len(info['trials']),2)
        self.assertGreater(info['trials'][0]['rows'],0)
        self.assertLess(len(packet),len(data)//4)

    def test_device_if_installed(self):
        try:
            import torch
        except ImportError:
            self.skipTest('optional PyTorch missing')
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        data = b'ab'*8192
        packet,info = gpu.search(data,64,torch,device)
        self.assertGreater(info['trials'][0]['rows'],0)
        self.assertEqual(ar.decode(packet,len(data)),data)

    def test_ledger(self):
        record = json.loads((Path(__file__).parent/'evidence/neural_mdl.json').read_text())
        control = record['control']
        self.assertEqual(control['output_sha256'],record['forced']['output_sha256'])
        self.assertEqual(record['input_sha'],record['decode']['output_sha256'])
        runs = record['forced']['gpu']['chunks'][0]
        for a,b in zip(record['rows'],runs['trials'],strict=True):
            self.assertTrue(a['exact'])
            self.assertEqual(a['step'],b['steps'])
            self.assertEqual(a['total'],b['packet_bytes']+arc.HEADER.size+arc.FRAME.size)
            self.assertEqual(a['total'],a['model']+a['stream']+97)
        best = min(record['rows'],key=lambda x:x['total'])
        self.assertEqual(best['step'],runs['checkpoint'])
        self.assertGreater(best['total'],control['output_bytes'])
        self.assertGreater(record['fast_stream_floor'],control['output_bytes'])

    def test_floor(self):
        from benchmark_neural import bound
        self.assertEqual(bound([4,4]),6)  # binomial(8,4)=70
        self.assertEqual(bound([12345,0]),0)

    def test_screen(self):
        data = bytes(range(256))*8
        with patch.object(gpu,'device',side_effect=AssertionError('must not load CUDA')) as probe:
            t = gpu.Trainer()
            self.assertEqual(t.offer(data,b'Rz'),b'Rz')
            self.assertEqual(t.report['screened'],1)
            probe.assert_not_called()

    def test_arithmetic(self):
        rng = random.Random(198)
        for row in ([65535]*256,[65535]+[1]*255,[1]*255+[65535]):
            rows = [ar.cdf(row)]*256
            for n in list(range(32))+[1000]:
                data = rng.randbytes(n)
                blob = ar.code(rows,data)
                self.assertEqual(ar.code(rows,stream=blob,size=n),data)
                for bad in (blob[:-1],blob+b'x'):
                    with self.assertRaises(ValueError):
                        ar.code(rows,stream=bad,size=n)

    def test_legacy(self):
        data = b'old member'
        table = zlib.compress(bytes(65536))
        packet = struct.pack('<cI',b'\x04',len(table))+table+zlib.compress(data)
        self.assertEqual(arc.decode_member(packet,len(data),len(data),b'MNAD',
                                          arc.MEMBERS[b'MNAD'],None),data)

    def test_member(self):
        data = bytes(range(256))*8
        packet,_ = self.make_member(data)
        self.assertEqual(gpu.decode(packet,len(data)),data)
        for bad in (packet[:-1],packet+b'x',packet[:4],packet[:6]+b'bad',
                    packet[:5]+bytes(4)+packet[9:]):
            with self.assertRaises(ValueError):
                gpu.decode(bad,len(data))
        with self.assertRaises(ValueError):
            gpu.decode(packet,len(data)-1)
        with self.assertRaises(ValueError):
            arc.decode_member(packet,len(data),len(data),b'MNAD',arc.MEMBERS[b'MNAD'],None)
        with self.assertRaises(ValueError):
            ar.parse_model(bytes(32)+gpu.store([0]*256))

    def make_member(self,data):
        weights = [1]*256
        weights[97] = weights[98] = 65535
        model = bytes(32)+gpu.store(weights)
        stream = ar.code(ar.parse_model(model),data)
        return ar.PREFIX.pack(ar.TAG,len(model),zlib.crc32(data))+model+stream,{}
    @patch.object(gpu,'device',return_value=(Mock(),0))
    def test_failure(self,device):
        with patch.object(gpu,'train',side_effect=RuntimeError('CUDA OOM')):
            optional = gpu.Trainer()
            self.assertEqual(optional.offer(b'x',bytes(100)),bytes(100))
            self.assertFalse(optional.active)
            with self.assertRaises(RuntimeError):
                gpu.Trainer(strict=True).offer(b'x',b'prior')

    @patch.object(gpu,'device',return_value=(Mock(),0))
    @patch.object(gpu,'search')
    def test_mixed_frames(self,train,device):
        train.side_effect=lambda data,*args:self.make_member(data)
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            src,out,restored = w/'input',w/'archive',w/'restored'
            src.write_bytes(b'ab'*(arc.MIB//2)+b'end')
            trainer = gpu.Trainer(strict=True)
            with patch.object(arc,'member',side_effect=lambda data,*args:b'\0'+data):
                fmt = arc.pack(src,out,w,arc.MIB,[],gpu=trainer)
            self.assertEqual(fmt,'MNAE')
            self.assertEqual([r['selected'] for r in trainer.report['chunks']],[True,False])
            expected = arc.HEADER.size+2*arc.FRAME.size+src.stat().st_size+2
            self.assertEqual(out.stat().st_size,expected-trainer.report['saved_bytes'])
            # Decode in a clean interpreter without site packages.
            subprocess.run([sys.executable,'-S',arc.__file__,'decompress',out,restored],
                           check=True,capture_output=True)
            self.assertEqual(src.read_bytes(),restored.read_bytes())
            self.assertEqual(train.call_count,2)

    def test_cli_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            src = w/'input'
            src.write_bytes(b'gpu fallback')
            cmd = [sys.executable,'-S',arc.__file__]
            for mode in ('gpu','compress'):
                run = subprocess.run([*cmd,mode,src,w/mode],check=True,capture_output=True)
                if mode=='gpu':
                    self.assertEqual(json.loads(run.stdout)['gpu']['backend'],'cpu')
            self.assertEqual((w/'gpu').read_bytes(),(w/'compress').read_bytes())
            fail = subprocess.run([*cmd,'gpu',src,w/'strict','--require-cuda'],capture_output=True)
            self.assertNotEqual(fail.returncode,0)
            self.assertIn(b'CUDA',fail.stderr)
            self.assertFalse((w/'strict').exists())
