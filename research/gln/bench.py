"""Build, fully replay and price the seven Lean-defined OCM1 routes."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from optimization import sfx

NAMES = ['OCM1', 'nibble', 'delta', 'transport', 'd2', 'E4', 'Frob3']


def run(src, target, work):
    start, wall = sfx.cpu(), time.monotonic()
    if not src.is_file() or src.stat().st_size > 1 << 26:
        raise ValueError('require a regular input up to 64 MiB')
    if target.exists() or target.is_symlink():
        raise ValueError('use a new output path')
    raw = src.read_bytes()
    if not 1 <= len(raw) <= 1 << 26:
        raise ValueError('require 1 to 67108864 bytes')
    spec = sfx.tool(work, 'lean', '--run', ROOT/'research/gln/Gln.lean')
    d2, e4, tables = spec.split(b'\n', 2)
    if len(tables) != len(NAMES)*65536:
        raise ValueError('unexpected Lean table length')
    proof = sfx.cpu()
    sfx.tool(work, 'g++', '-O3', ROOT/'core/online.cpp', '-lz', '-o', 'online')
    compiler = sfx.cpu()
    rows = []
    best = None
    for i, name in enumerate(NAMES):
        before = sfx.cpu()
        table = tables[i*65536:(i+1)*65536]
        flags = ['-DONLINE']
        if i:
            flags.append(f'-DGLN_ROUTE={i}')
        if i in (4, 5):
            flags.append('-DGLN_COEFF=' + (d2 if i == 4 else e4).decode())
        # Each entry is indexed by the previous raw byte and current byte.
        data = bytes(table[a*256+x] for a, x in zip(b'\0'+raw, raw))
        (work/'raw').write_bytes(data)
        transformed = sfx.cpu()
        packet = sfx.tool(work, './online', 'c', 'raw')
        if packet[:4] != b'OCM1' or int.from_bytes(packet[4:8], 'little') != len(raw):
            raise ValueError('bad OCM1 frame')
        payload = packet[12:]
        (work/'payload').write_bytes(payload)
        coded = sfx.cpu()
        sfx.tiny(work, len(raw), flags)
        image = (work/'image').read_bytes()
        built = sfx.cpu()
        recovered = sfx.tool(work, './image')
        decoded = sfx.cpu()
        if recovered != raw:
            raise ValueError(name + ' reconstruction failed')
        row = dict(name=name, payload=len(payload), overhead=len(image)-len(payload),
                   total=len(image), image_sha256=sfx.sha(image),
                   recovered_sha256=sfx.sha(recovered), transform=transformed-before,
                   encode=coded-transformed, build=built-coded, decode=decoded-built)
        rows.append(row)
        if best is None or len(image) < len(best):
            best = image
        print(name, len(image), file=sys.stderr, flush=True)
    with target.open('xb') as output:
        output.write(best)
    target.chmod(0o755)
    return dict(size=len(raw), sha256=hashlib.sha256(raw).hexdigest(), rows=rows,
                winner=NAMES[sfx.choose([r['total'] for r in rows])],
                setup_lean_cpu=proof-start, compiler_cpu=compiler-proof,
                total_cpu=sfx.cpu()-start, wall=time.monotonic()-wall,
                max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('target', type=Path)
    args = p.parse_args()
    if args.target.exists() or args.target.is_symlink():
        p.error('use a new output path')
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(args.source, args.target, Path(tmp)), indent=2))
