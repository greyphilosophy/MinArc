"""Run on a Spark from a built checkout with CUDA-enabled PyTorch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

CLI = Path(__file__).resolve().with_name('minarc.py')


def diagnostic(root, trainer):
    """Isolate the neural path from the full General competition."""
    from minarc import HEADER, FRAME
    data = b'ab'*8192
    packet = trainer.offer(data,b'\x00'+data)
    detail = trainer.report['chunks'][-1]
    if not detail['selected'] or packet[:1]!=b'\x05':
        raise RuntimeError('arithmetic member lost to literal on diagnostic')
    chosen = next(x for x in detail['trials'] if x['steps']==detail['checkpoint'])
    if not chosen['rows']:
        raise RuntimeError('no active neural rows')
    src,dst = root/'diagnostic.min',root/'diagnostic.out'
    src.write_bytes(HEADER.pack(b'MNAE',len(data),8<<20,hashlib.sha256(data).digest())
                    + FRAME.pack(len(data),len(packet),hashlib.sha256(packet).digest())+packet)
    subprocess.run([sys.executable,'-S',CLI,'decompress',src,dst],check=True,
                   env=dict(os.environ,CUDA_VISIBLE_DEVICES=''),stdout=subprocess.DEVNULL)
    if dst.read_bytes()!=data:
        raise RuntimeError('neural-only replay failed')
    return dict(exact=True,archive_bytes=src.stat().st_size,against='literal',**detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = args.source
        if src is None:
            src = root/'fixture'
            src.write_bytes(bytes((i*13+i//173)%256 for i in range(65536)))
        if not src.is_file() or not src.stat().st_size:
            parser.error('expected a nonempty file')
        archive, dst = root/'archive', root/'decoded'
        raw = subprocess.check_output([sys.executable,CLI,'gpu',src,archive,'--require-cuda'])
        result = json.loads(raw)
        gpu = result['gpu']
        if gpu['backend']!='cuda' or not gpu['trained']:
            raise RuntimeError('no completed CUDA training')
        subprocess.run([sys.executable,CLI,'decompress',archive,dst],check=True,
                       env=dict(os.environ,CUDA_VISIBLE_DEVICES=''),stdout=subprocess.DEVNULL)
        with src.open('rb') as a, dst.open('rb') as b:
            while True:
                block = a.read(1<<20)
                if block!=b.read(1<<20):
                    raise RuntimeError('recovery mismatch')
                if not block:
                    break
        from optimization.gpu import Trainer
        run = diagnostic(root,Trainer(64,strict=True))
        print(json.dumps(dict(result,exact=True,diagnostic=run),indent=2))


if __name__=='__main__':
    main()
