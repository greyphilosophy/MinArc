"""Reproduce the staged full-stream comparison in a new work directory."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import minarc
from optimization import format_tree


def sha(raw):
    return hashlib.sha256(raw).digest()


def frame(data, packet):
    return (minarc.HEADER.pack(b'MNA1', len(data), 8 << 20, sha(data))
            + minarc.FRAME.pack(len(data), len(packet), sha(packet)) + packet)


def timed(label, command, dest=None):
    with open(label + '.log', 'wb') as log, open(dest or os.devnull, 'wb') as output:
        start = time.monotonic()
        process = subprocess.Popen(command, stdout=output if dest else log, stderr=log,
                                   env=dict(os.environ, OMP_NUM_THREADS='1'))
        _, status, usage = os.wait4(process.pid, 0)
        wall = time.monotonic() - start
        process.returncode = os.waitstatus_to_exitcode(status)
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)
    return dict(user=usage.ru_utime, system=usage.ru_stime, wall=wall, kib=usage.ru_maxrss)


def benchmark(raw_path, archive, paq, directory):
    directory.mkdir()
    os.chdir(directory)
    data = raw_path.read_bytes()
    if not 4096 <= len(data) <= 8 << 20:
        raise ValueError('expected one eligible member')
    cli = [sys.executable, ROOT/'minarc.py', 'decompress']
    records = {}
    for mode in ('base', 'forest', 'tree', 'paq'):
        encoded = Path(mode + ('.paq8px218' if mode == 'paq' else '.mna'))
        restored = Path(mode + '.out')
        encode = None
        if mode == 'base':
            encoded.write_bytes(archive.read_bytes())
        elif mode == 'forest':
            encode = timed(mode, [minarc.CORE/'online','forest',raw_path], 'packet')
            encoded.write_bytes(frame(data, Path('packet').read_bytes()))
        elif mode == 'tree':
            encode = timed(mode, [sys.executable, Path(__file__).resolve(), '--tree', raw_path, encoded])
        else:
            encode = timed(mode, [paq, '-5', raw_path, encoded])
        cmd = [paq, '-d', encoded, restored] if mode=='paq' else [*cli, encoded, restored, '-j', '1']
        decode = timed(mode+'-read', cmd)
        if restored.read_bytes() != data:
            raise ValueError(mode + ' failed reconstruction')
        wire = encoded.read_bytes()
        records[mode] = dict(size=len(wire), sha=sha(wire).hex(), encode=encode,
                             decode=decode, restored=sha(restored.read_bytes()).hex())
        Path('records.json').write_text(json.dumps(records, indent=2))
    return min(('base','forest','tree'), key=lambda m:records[m]['size'])


if __name__ == '__main__':
    if sys.argv[1:2] == ['--tree']:
        raw = Path(sys.argv[2]).read_bytes()
        Path(sys.argv[3]).write_bytes(frame(raw, format_tree.encode(raw)))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        for arg in ('raw', 'archive', 'paq', 'work'):
            parser.add_argument(arg, type=Path)
        args = parser.parse_args()
        print(benchmark(args.raw.resolve(), args.archive.resolve(),
                        args.paq.resolve(), args.work.resolve()))
