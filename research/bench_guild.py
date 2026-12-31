"""Run from the repo root. Compare complete General archives, including framing."""
import hashlib
import json
import math
import struct
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
import zlib


def samples():
    rng = random.Random(73021)
    text = Path('proofs/Primitives.lean').read_bytes()
    binary = zlib.compress(text) + bytes(range(256))*40
    yield 'text', text
    yield 'binary', binary
    yield 'mixed', text[:8192] + rng.randbytes(8192) + binary[:8192]
    yield 'repetition', (b'minarc\0' * 2400)
    yield 'noise', rng.randbytes(16384)
    # Diagnostic: eight individually repetitive columns with different periods.
    columns = [(rng.randbytes(period)*64)[:1024] for period in (17,23,31,37,43,47,53,59)]
    yield 'lanes', bytes(x for row in zip(*columns) for x in row)*2
    # Independent structured example with 32 sinusoidal float32 columns.
    yield 'waves', b''.join(struct.pack('<f', math.sin(i * 10000**(-k/32)))
                            for i in range(128) for k in range(32))


def invoke(args, variant):
    cmd = [sys.executable, 'minarc.py']
    if variant in ('zlib', 'original'):
        # Benchmark-only ablations. The actual encoder, framing and reader are shared.
        script = 'import runpy; from optimization import guild_codec as g; '
        if variant == 'zlib':
            script += "g.PROGRAMS = ('',); "
        else:
            script += "g.simplify_guild = lambda p: p; "
        cmd = [sys.executable, '-c', script + "runpy.run_path('minarc.py',run_name='__main__')"]
    result = json.loads(subprocess.check_output(cmd + args, env=dict(os.environ, OMP_NUM_THREADS='1')))
    return [result[k] for k in ('output_bytes', 'cpu_s', 'wall_s', 'peak_process_KiB')]


def main():
    print(json.dumps(dict(machine=platform.machine(), python=platform.python_version(),
                          zlib=zlib.ZLIB_RUNTIME_VERSION, threads=1, chunk=1048576,
                          compiler=subprocess.check_output(['g++','--version'], text=True).splitlines()[0])))
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / 'raw'
        for name, data in samples():
            src.write_bytes(data)
            sizes = {}
            for variant in ('baseline', 'zlib', 'original', 'optimized'):
                wire = Path(folder) / variant
                dest = Path(folder) / (variant + '.raw')
                args = ['compress', str(src), str(wire), '--chunk-mib', '1']
                if variant != 'baseline':
                    args.append('--guild')
                enc = invoke(args, variant)
                dec = invoke(['decompress', str(wire), str(dest)], 'reader')
                packet = wire.read_bytes()[88:]
                program = packet[2:2+packet[1]].decode() if packet[:1] == b'\x01' else None
                assert dest.read_bytes() == data
                sizes[variant] = enc[0]
                print(json.dumps(dict(name=name, sha256=hashlib.sha256(data).hexdigest(),
                                      variant=variant, program=program, encode=enc, decode=dec)), flush=True)
                dest.unlink()
                wire.unlink()
            assert sizes['optimized'] <= sizes['original'] <= sizes['zlib'] <= sizes['baseline']


if __name__ == '__main__':
    main()
