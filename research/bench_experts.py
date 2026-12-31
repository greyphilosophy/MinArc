"""Replay each spatial offer in its own directory with bounded parallelism."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from bench_spatial import bench, m, clock, elapsed, digest, frame


def one(args):
    src, root, mode = args
    return bench(src, root / str(mode), (mode,))


def compare(src, root, workers=3):
    start = clock()
    root.mkdir()
    raw = src.read_bytes()
    winner = frame(raw, b'\0'+raw)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        # Submit expensive models first. Restore selector order before ties.
        jobs = [(src, root, mode) for mode in reversed(m.SPATIAL_MODES)]
        results = list(pool.map(one, jobs))[::-1]
    rows = []
    for r in results:
        row, = r['rows']
        if r['sha'] != digest(raw).hex():
            raise ValueError('input changed')
        rows.append(row)
        if row['total'] < len(winner):
            winner = (root / str(row['mode']) / 'winner.mna').read_bytes()
            if digest(winner).hex() != row['sha']:
                raise ValueError('price mismatch')
    (root/'winner.mna').write_bytes(winner)
    receipt = dict(raw=len(raw), sha=digest(raw).hex(), rows=rows, workers=workers,
                   minimum=len(winner), reader=results[0]['reader'],
                   peak_kib=max(r['peak_kib'] for r in results), total=elapsed(start))
    (root/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    compare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
