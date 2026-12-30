"""Search reversible block operators and measure complete MinArc OCM1 images."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from optimization import sfx

BLOCK = 16384
ZERO = (0, 0, 0)
FAMILIES = ('annihilator', 'diagonal', 'symmetry', 'sparse')
LAGS = (1, 2, 3, 4, 8, 16, 32, 64, 80, 128)


def menu():
    yield 'annihilator', [(1, a, 2*a) for a in LAGS if a < 128]
    yield 'diagonal', [(2, a, 0) for a in LAGS if a & (a-1) == 0]
    yield 'symmetry', [(3, a, 0) for a in LAGS]
    yield 'sparse', [(tag, a, b) for a in LAGS for b in LAGS
                     for tag in (4, 5) if a < b or (tag == 5 and a > b)]


def discover(data, trials=None):
    # Cheap screen on the first 4096 bytes. Re-evaluate the two strongest
    # proposals per family on the full block with an independent proxy.
    plans = {name: bytearray() for name in (*FAMILIES, 'joint')}
    streams = {name: bytearray() for name in plans}
    estimates = dict.fromkeys(plans, 0)
    for start in range(0, len(data), BLOCK):
        raw = data[start:start+BLOCK]
        x = np.frombuffer(raw, dtype=np.uint8)
        padded = np.pad(x, (255, 0))
        lag = {i: padded[255-i:255-i+len(x)] for i in range(1, 256)}
        index = np.arange(len(x))

        def apply(op, n):
            tag, a, b = op
            y, u = x[:n], lag[a][:n]
            if tag == 2:
                return y ^ np.where(index[:n] & a, u, np.uint8(0))
            if tag == 3:
                return y ^ u
            v = lag[b][:n]
            return y-u-u+v if tag == 1 else y-u-v if tag == 4 else y-u+v

        def score(op):
            counts = np.bincount(apply(op, 4096), minlength=256)
            c = counts[counts > 0]
            return -np.dot(c, np.log2(c))

        base = (len(zlib.compress(raw, 1)), ZERO, raw)
        winners = {}
        for name, ops in menu():
            choices = [base]
            for op in sorted(ops, key=score)[:2]:
                y = apply(op, BLOCK).tobytes()
                choices.append((len(zlib.compress(y, 1)), op, y))
            if trials is not None and name in trials:
                for price, op, block in choices[1:]:
                    if block != raw:
                        trials[name].append((price-base[0], start//BLOCK, op, block))
            winners[name] = min(choices)
        winners['joint'] = min(winners.values())
        for name, (price, op, block) in winners.items():
            plans[name].extend(op)
            streams[name].extend(block)
            estimates[name] += base[0]-price
    return [(name, bytes(streams[name]), bytes(plans[name]), estimates[name])
            for name in plans]


def measure(args):
    online, raw, name, data, plan, gain = args
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        t = sfx.cpu()
        (work/'raw').write_bytes(data)
        packet = sfx.tool(work, online, 'c', 'raw')
        if packet[:4] != b'OCM1' or int.from_bytes(packet[4:8], 'little') != len(raw):
            raise ValueError('invalid OCM1')
        payload = packet[12:]
        coded = sfx.cpu()
        (work/'payload').write_bytes(payload+plan)
        flags = ['-DONLINE']
        if plan:
            flags.append(f'-DOPERATOR_PLAN={len(payload)}')
        sfx.tiny(work, len(raw), flags)
        image = (work/'image').read_bytes()
        built = sfx.cpu()
        recovered = sfx.tool(work, './image')
        decoded = sfx.cpu()
        if recovered != raw:
            raise ValueError(name+' mismatch')
        row = dict(name=name, payload=len(payload), selectors=len(plan),
                   reader=len(image)-len(payload)-len(plan), total=len(image),
                   changed=sum(t != 0 for t in plan[::3]), proxy_payload_gain=gain,
                   encode=coded-t, build=built-coded, decode=decoded-built,
                   sha256=sfx.sha(image), recovered=sfx.sha(recovered),
                   child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        return row, image


def run(source, output, jobs):
    wall, start = time.monotonic(), sfx.cpu()
    checks = []
    if source.is_dir():
        parts = []
        for line in (ROOT/'research/calgary.sha256').read_text().splitlines():
            h, name = line.split()
            part = (source/name).read_bytes()
            if sfx.sha(part) != h:
                raise ValueError(name)
            checks.append((name, len(part), h))
            parts.append(part)
        raw = b''.join(parts)
    else:
        raw = source.read_bytes()
    if not 1 <= len(raw) <= 1 << 26:
        raise ValueError('expected 1 byte to 64 MiB')
    with tempfile.TemporaryDirectory() as tmp:
        online = Path(tmp)/'online'
        sfx.tool(tmp, 'g++', '-O3', ROOT/'core/online.cpp', '-lz', '-o', online)
        ready = sfx.cpu()
        routes = [('identity', raw, b'', 0), *discover(raw)]
        searched = sfx.cpu()
        with ProcessPoolExecutor(jobs) as pool:
            results = list(pool.map(measure, [(online, raw, *r) for r in routes]))
        rows = [r for r, _ in results]
        best, image = min(results, key=lambda item: item[0]['total'])
        with output.open('xb') as f:
            f.write(image)
        output.chmod(0o755)
        before = sfx.cpu()
        replay = sfx.tool(tmp, output.resolve())
        if replay != raw:
            raise ValueError('winner mismatch')
        offset = 0
        for name, n, h in checks:
            if sfx.sha(replay[offset:offset+n]) != h:
                raise ValueError(name)
            offset += n
        end = sfx.cpu()
        return dict(source=sfx.sha(raw), size=len(raw), files=checks, jobs=jobs,
                    setup=ready-start, discovery=searched-ready, replay=end-before,
                    cpu=end-start, wall=time.monotonic()-wall, winner=best['name'],
                    rows=rows, plans={n: p.hex() for n, _, p, _ in routes})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.output, args.jobs), indent=2))
