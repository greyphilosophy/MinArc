"""Run on a Spark from a built checkout with CUDA-enabled PyTorch."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

CLI = Path(__file__).resolve().with_name('minarc.py')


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
        print(json.dumps(dict(result,exact=True),indent=2))


if __name__=='__main__':
    main()
