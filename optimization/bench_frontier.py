"""Compare reconstruction alone and depth-two transform search on the same files."""
import hashlib
import json
import platform
import random
import subprocess
import tempfile
import zlib
from pathlib import Path

from .bench_reconstruction import examples as controls, run


def examples():
    # Development fixtures exercise composition, sparse corrections and pruning.
    raw = bytearray(v & 7 for v in random.Random(672).randbytes(4096))
    for _ in range(2):
        for i in range(1, len(raw)):
            raw[i] = (raw[i-1] + raw[i]) & 255
    yield 'double_sum', bytes(raw)
    nibbles = bytearray(v & 240 for v in random.Random(42).randbytes(4096))
    for i in (19, 71, 519, 1223):
        nibbles[i] |= 7
    yield 'high_nibbles', bytes(nibbles)
    yield 'ramp', bytes(range(256))*16
    for label, raw in controls():
        if label in ('text', 'binary', 'mixed', 'repeats', 'noise'):
            yield label, raw


def measure(root, label, raw):
    src = root/'src'
    src.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    row = dict(label=label, size=len(raw), sha256=sha)
    trials = [('base', [])]
    if label == 'double_sum':
        trials.append(('limited', ['--frontier', '2', '--frontier-limit', '1']))
    trials.append(('frontier', ['--frontier', '2']))
    for name, flags in trials:
        archive = root/name
        dst = root/(name+'.out')
        enc = run('compress', src, archive, '--reconstruct', *flags)
        dec = run('decompress', archive, dst)
        if dst.read_bytes() != raw or dec['output_sha256'] != sha:
            raise ValueError(f'{label}/{name} recovery mismatch')
        if (enc['output_sha256'] != hashlib.sha256(archive.read_bytes()).hexdigest()
                or enc['output_bytes'] != archive.stat().st_size
                or dec['input_bytes'] != archive.stat().st_size):
            raise ValueError(f'{label}/{name} archive receipt mismatch')
        row[name] = dict(encode=enc, decode=dec)
        if flags:
            prior = row['base']['encode']
            stats = enc['frontier']
            if stats['prior_bytes'] != prior['output_bytes'] or stats['upper'] > stats['prior_bytes']:
                raise ValueError(f'{label}/{name} incumbent mismatch or regression')
            if not stats['wins'] and enc['output_sha256'] != prior['output_sha256']:
                raise ValueError(f'{label}/{name} changed incumbent')
            if not (stats['lower'] <= stats['upper'] == enc['output_bytes']
                    and stats['gap'] == stats['upper']-stats['lower']):
                raise ValueError(f'{label}/{name} incorrect bounds')
            if name == 'frontier' and stats['gap']:
                raise ValueError(f'{label} unfinished depth-two search')
    if 'limited' in row:
        limited = row['limited']['encode']['frontier']
        if not limited['lower'] <= enc['output_bytes'] <= limited['upper']:
            raise ValueError('limited search excluded the optimum')
    return row


def main():
    print(json.dumps(dict(python=platform.python_version(), arch=platform.machine(),
                          zlib=zlib.ZLIB_RUNTIME_VERSION, threads=1, chunk_mib=8,
                          compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
                          base=['--reconstruct'], frontier=['--reconstruct','--frontier','2'],
                          limited=['--reconstruct','--frontier','2','--frontier-limit','1'])))
    for label, raw in examples():
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(measure(Path(tmp), label, raw)), flush=True)


if __name__ == '__main__':
    main()
