"""Run the mixed-alphabet development fixture and four small controls."""
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return json.loads(subprocess.check_output([sys.executable,ROOT/'minarc.py',*args]))


def bench():
    rng = random.Random(721)
    samples = dict(mixed=bytes(rng.choices(b'Qz',k=8192))+rng.randbytes(8192),
                   text=(ROOT/'README.md').read_bytes()[:8192],
                   binary=bytes(range(256))*32, constant=b'x'*8192, noise=rng.randbytes(8192))
    for name, data in samples.items():
        result = dict(name=name, n=len(data), sha256=hashlib.sha256(data).hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/'in').write_bytes(data)
            for label,flags in [('prior',[]),('splice',['--splice'])]:
                arc = d/label
                out = d/(label+'.out')
                enc = run('compress',d/'in',arc,*flags)
                dec = run('decompress',arc,out)
                if out.read_bytes() != data:
                    raise ValueError('reconstruction mismatch')
                result[label] = dict(encode=enc,decode=dec)
            if (d/'splice').stat().st_size > (d/'prior').stat().st_size:
                raise ValueError('regression')
        print(json.dumps(result), flush=True)


if __name__ == '__main__':
    bench()
