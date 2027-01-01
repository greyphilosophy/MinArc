"""Portable member tests plus a real device smoke test when PyTorch is present."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

import minarc as arc
from optimization import gpu


class GPU(unittest.TestCase):
    def test_predictor(self):
        # Same update code used by the CUDA implementation.
        try:
            import numpy as np
        except ImportError:
            self.skipTest("NumPy reference unavailable")
        rng = np.random.default_rng(198)
        raw = np.empty(2050,dtype=int)
        inputs = np.arange(65536)[:,None]
        features = (((inputs >> np.arange(16))&1)*2-1).astype('f')
        features = np.column_stack((features,np.ones(len(features),'f')))
        w = rng.normal(0,.15,size=(17,64)).astype('f')
        v = rng.normal(0,.05,size=(64,8)).astype('f')
        # Lag-two byte predictor, with two independent starting bytes.
        raw[::2] = 0x55
        raw[1::2] = 0xaa
        batches = [np.arange(2,258)]*12
        scores = gpu.optimize(np,features,raw,batches,w,v)
        table = np.packbits(scores>0,axis=1,bitorder='little').tobytes()
        self.assertEqual((table[0x55aa],table[0xaa55]),(0x55,0xaa))
        data = raw.astype('uint8').tobytes()*64
        self.assertEqual(gpu.decode(gpu.encode(data,table),len(data)),data)

    def test_device_if_installed(self):
        try:
            import torch
        except ImportError:
            self.skipTest('optional PyTorch missing')
        target = 'cuda' if torch.cuda.is_available() else 'cpu'
        data = bytes(range(256))*8
        table = gpu.train(torch,torch.device(target),data,4)
        self.assertEqual(gpu.decode(gpu.encode(data,table),len(data)),data)

    def test_member(self):
        data = bytes(range(256))*8
        packet = gpu.encode(data,bytes(range(256))*256)
        self.assertEqual(gpu.decode(packet,len(data)),data)
        for bad in (packet[:-1],packet+b'x',packet[:4],packet[:6]+b'bad'):
            with self.assertRaises(ValueError):
                gpu.decode(bad,len(data))
        with self.assertRaises(ValueError):
            gpu.decode(packet,len(data)-1)
        with self.assertRaises(ValueError):
            arc.decode_member(packet,len(data),len(data),b'MNAC',arc.MEMBERS[b'MNAC'],None)

    @patch.object(gpu,'device',return_value=(Mock(),0))
    def test_failure(self,device):
        with patch.object(gpu,'train',side_effect=RuntimeError('CUDA OOM')):
            optional = gpu.Trainer()
            self.assertEqual(optional.offer(b'x',b'prior'),b'prior')
            self.assertFalse(optional.active)
            with self.assertRaises(RuntimeError):
                gpu.Trainer(strict=True).offer(b'x',b'prior')

    @patch.object(gpu,'device',return_value=(Mock(),0))
    @patch.object(gpu,'train',return_value=bytes(gpu.TABLE))
    def test_mixed_frames(self,train,device):
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            src,out,restored = w/'input',w/'archive',w/'restored'
            src.write_bytes(b'ab'*(arc.MIB//2)+b'end')
            trainer = gpu.Trainer()
            with patch.object(arc,'member',side_effect=lambda data,*args:b'\0'+data):
                fmt = arc.pack(src,out,w,arc.MIB,[],gpu=trainer)
            self.assertEqual(fmt,'MNAD')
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
