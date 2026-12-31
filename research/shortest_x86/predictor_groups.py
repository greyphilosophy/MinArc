"""Bounded page-order search inside a solid, self-contained ELF stream."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zlib

from optimization import segments
from . import standalone as s
from .bench_deflate import clock, elapsed, cases, digest

IDENTITY = bytes.fromhex('0123456789abcdef')


def grouped(data, predictors):
    compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
    plans, stream = bytearray(), bytearray()
    tried = 0
    for i in range(0, len(data), segments.LIMIT):
        page = data[i:i+segments.LIMIT]
        options = {IDENTITY: page}
        options.update(segments.arrangements(page, False))
        if predictors:
            options.update(segments.arrangements(page, True))
        # Rank by the exact cost of ending here. Continue the winning
        # unflushed state. This is greedy across pages, not exhaustive.
        def price(plan):
            trial = compressor.copy()
            return len(trial.compress(options[plan])) + len(trial.flush())
        best = min(options, key=price)
        tried += len(options)
        plans.extend(best)
        stream.extend(compressor.compress(options[best]))
    stream.extend(compressor.flush())
    packet = (len(plans)//8).to_bytes(4, 'little') + plans + stream
    return s.image(packet, 'grouped'), dict(schedule=len(plans)+4, payload=len(stream),
                                            orders_tried=tried)


def replay(blob, data):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'read'
        s.write(path, blob)
        start = clock()
        raw = subprocess.check_output([path], cwd=tmp, env={}, timeout=60)
        cost = elapsed(start)
        if raw != data:
            raise ValueError('standalone mismatch')
        return cost


def optimize(data):
    begin = clock()
    rows = []
    winner = None
    for name in ('fast', 'byte', 'predictor'):
        t = clock()
        if name == 'fast':
            blob, prior = s.choose(data)
            payload = dict(deflate=prior['deflate_payload'], literal=len(data),
                           period=len(data[:256]))[prior['selected']]
            if prior['selected'] == 'period':
                payload = len(blob)-s.HEADER-8-len(s.compile_reader('period')[1])
            meta = dict(schedule=0, payload=payload, menu=prior)
        else:
            blob, meta = grouped(data, name == 'predictor')
        overhead = s.HEADER + 8
        reader = len(blob)-overhead-meta['schedule']-meta['payload']
        row = dict(name=name, total=len(blob), framing=overhead, reader=reader,
                   encode_build=elapsed(t), elf_sha256=digest(blob), **meta)
        row['decode'] = replay(blob, data)
        rows.append(row)
        if winner is None or len(blob) < len(winner):
            winner, selected = blob, name
    return winner, dict(input_bytes=len(data), sha256=digest(data), rows=rows,
                        minimum=len(winner), selected=selected, cost=elapsed(begin),
                        zlib=zlib.ZLIB_RUNTIME_VERSION, threads=1,
                        compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0])


if __name__ == '__main__':
    raw = dict(cases(Path(sys.argv[1])))['calgary-solid']
    print(json.dumps(optimize(raw)[1], indent=2))
