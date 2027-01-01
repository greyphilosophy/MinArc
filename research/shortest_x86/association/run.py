"""Run the full seven-plan matrix, then verify the least expensive image."""
import json
import resource
import sys
from pathlib import Path
from ..champions.native import verify_pinned
from ..suffix import bench
from ..suffix.models import r
from .models import generate, PLANS


def select(rows, plans=PLANS):
    keys = {(name, col) for name in plans for col in (True, False)}
    for row in rows:
        if type(row['columns']) is not bool:
            raise ValueError('layout')
        key = row['name'], row['columns']
        if key not in keys:
            raise ValueError('duplicate or unknown plan')
        keys.remove(key)
        if any(type(row[k]) is not int or row[k] <= 0 for k in ('main','packed','total')):
            raise ValueError('invalid charge')
        if row['total'] != 61369 + row['main'] + row['packed']:
            raise ValueError('inconsistent price')
    if keys:
        raise ValueError('incomplete matrix')
    return min(rows, key=lambda row: row['total'])


def run(w, seed, cal, signals):
    start = r.clock()
    bench.run(w, seed, cal, signals, list(PLANS), generate)
    rows = json.loads((w/'results.json').read_text())['rows']
    winner = select(rows)
    verify_pinned(w/'winner.run', cal, w/'native.json', winner['total'], winner['sha'])
    report = dict(winner=winner, cost=r.elapsed(start),
                  peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    (w/'verified.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    print(json.dumps(run(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
