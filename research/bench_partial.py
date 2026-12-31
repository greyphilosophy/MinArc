"""Replay current and historical spatial winners and verify receipt linkage."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from bench_spatial import bench, m, frame, digest, clock, elapsed


def measure(inputs):
    src, root, mode = inputs
    return bench(src, root / str(mode), (mode,))


def compare(src, root, workers=2):
    start = clock()
    root.mkdir()
    raw = src.read_bytes()
    historical = json.loads((m.ROOT/'evidence/votes.json').read_text())
    if digest(raw).hex() != historical['sha']:
        raise ValueError('historical receipt is for a different image')
    routes = json.loads((m.ROOT/'evidence/routes.json').read_text())
    if routes['sha'] != historical['sha']:
        raise ValueError('route receipt mismatch')
    modes = (98, 101)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(measure, [(src,root,v) for v in modes]))
    rows = [r['rows'][0] for r in results]
    for r in results:
        if r['sha'] != historical['sha']:
            raise ValueError('input changed')
    for r in rows[:-1]:
        old = next(v for v in historical['rows'] if v['mode']==r['mode'])
        if old['sha'] != r['sha']:
            raise ValueError('legacy archive mismatch')
    # Combine fresh and prior prices without inventing new timings.
    all_rows = {r['mode']:r for r in historical['rows'] + rows}
    if tuple(all_rows) != m.SPATIAL_MODES:
        raise ValueError('unexpected selector list')
    prices = [r['total'] for r in all_rows.values()]
    prices.extend(r['total'] for r in routes['rows'])
    literal = frame(raw,b'\0'+raw)
    best = min([len(literal)]+prices)
    candidates = [literal]+[(root/str(k)/'winner.mna').read_bytes() for k in modes]
    winner = min(candidates,key=len)
    if len(winner)!=best or (winner!=literal and
            digest(winner).hex()!=all_rows[winner[m.HEADER.size+m.FRAME.size+16]]['sha']):
        raise ValueError('fresh winner required')
    (root/'winner.mna').write_bytes(winner)
    receipt = dict(raw=len(raw),sha=digest(raw).hex(),rows=rows,workers=workers,
                   prior='evidence/votes.json',minimum=best,reader=results[0]['reader'],
                   peak_kib=max(r['peak_kib'] for r in results),total=elapsed(start))
    (root/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    compare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
