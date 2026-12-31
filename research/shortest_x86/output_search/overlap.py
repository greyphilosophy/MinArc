"""Compare overlapping continuation sets on the compact grammar reader."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from optimality import incumbent
from compact_search import run_case, calgary, clock, elapsed, digest

MODES = (0, 1, 2, 3)
LEARNED = (0, 4, 5, 6, 7)


def select(rows, modes=MODES):
    if tuple(r['mode'] for r in rows) != modes:
        raise ValueError('incomplete overlap search')
    return min(rows, key=lambda r: r['bytes'])


def trial(data, out, mode):
    result = run_case(data, out, True, True, overlap=mode)
    row, = result.pop('rows')
    return dict(row, mode=mode, costs=result)


def main(target, out, modes=MODES):
    start = clock()
    data = calgary(target) if target.is_dir() else target.read_bytes()
    if not 0 < len(data) < 1 << 24:
        raise ValueError('expected 1..16777215 bytes')
    out.mkdir(mode=0o700)
    with ProcessPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(trial, data, out, mode) for mode in modes]
        rows = [task.result() for task in tasks]
    best = select(rows, modes)
    report = dict(target=digest(data), rows=rows, winner=best['sha'], bytes=best['bytes'],
                  elapsed=elapsed(start))
    report['optimality'] = incumbent(report)
    name = 'learned.json' if modes == LEARNED else 'overlap.json'
    (out/name).write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
