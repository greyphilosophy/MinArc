"""Paired CLI measurement; inputs are generated locally, never downloaded."""
import hashlib
import json
import platform
import random
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def examples():
    x = bytearray(random.Random(555).randbytes(54))
    while len(x) < 1366:
        x.append((x[-27] + x[-54]) & 255)
    yield 'late', bytes(2730) + x
    rng = random.Random(731)
    a, b = rng.randbytes(8192), rng.randbytes(8192)
    c = bytes(u ^ v for u, v in zip(a, b))
    yield 'parents', a + b + c + a[::-1] + b[::-1] + c[::-1] + a + b
    text = subprocess.check_output(['git', 'show', 'f2576d5:README.md'], cwd=ROOT)
    binary = Path('/bin/echo').read_bytes()
    yield 'text', text
    yield 'binary', binary
    yield 'mixed', text + binary + bytes(4096) + b
    yield 'repeats', b'finite-menu-comparison\n' * 1024
    yield 'noise', rng.randbytes(32768)


def run(*args):
    output = subprocess.check_output([sys.executable, ROOT/'minarc.py', *args, '-j', '1'])
    return json.loads(output)


def main():
    print(json.dumps(dict(python=platform.python_version(), arch=platform.machine(),
                          zlib=zlib.ZLIB_RUNTIME_VERSION, threads=1, chunk_mib=8,
                          compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0])))
    for label, raw in examples():
        row = dict(label=label, size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        # One 48-byte file header, one 40-byte frame, G, page header,
        # segment header, and a single raw DEFLATE body. No graph or taps.
        if len(raw) <= 65536:
            row['deflate_control'] = min(len(raw)+89, 97+len(zlib.compress(raw, 6, -15)))
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/'src'
            src.write_bytes(raw)
            for name, flags in [('base', []), ('reconstruct', ['--reconstruct'])]:
                packet = Path(tmp)/name
                dst = Path(tmp)/(name+'.out')
                enc = run('compress', src, packet, *flags)
                dec = run('decompress', packet, dst)
                if dst.read_bytes() != raw:
                    raise ValueError('recovery mismatch')
                row[name] = dict(encode=enc, decode=dec)
            if row['base']['encode']['output_bytes'] != enc['reconstruction']['prior_bytes']:
                raise ValueError('baseline changed')
            if enc['output_bytes'] > enc['reconstruction']['prior_bytes']:
                raise ValueError('archive size regression')
        print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
