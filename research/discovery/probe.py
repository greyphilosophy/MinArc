"""Diagnostic only. Force one use of each family that abstained on Calgary."""
import json
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bench import BLOCK, ROOT, measure, sfx, discover


def run(corpus):
    wall, start = time.monotonic(), sfx.cpu()
    raw = b''.join((corpus/line.split()[1]).read_bytes()
                   for line in (ROOT/'research/calgary.sha256').read_text().splitlines())
    report = json.loads(Path(__file__).with_name('results.json').read_text())
    if sfx.sha(raw) != report['source']:
        raise ValueError('corpus')
    names = [r['name'] for r in report['rows'] if r['selectors'] and not r['changed']]
    trials = {name: [] for name in names}
    discover(raw, trials)
    args = []
    selected = {}
    with tempfile.TemporaryDirectory() as tmp:
        online = Path(tmp)/'online'
        sfx.tool(tmp, 'g++', '-O3', ROOT/'core/online.cpp', '-lz', '-o', online)
        for name in names:
            delta, i, op, block = min(trials[name])
            plan = bytearray(3*((len(raw)+BLOCK-1)//BLOCK))
            plan[3*i:3*i+3] = bytes(op)
            data = raw[:i*BLOCK]+block+raw[(i+1)*BLOCK:]
            args.append((online, raw, name, data, bytes(plan), -delta))
            selected[name] = [i, op]
        ready = sfx.cpu()
        with ProcessPoolExecutor(2) as pool:
            rows = [r for r, _ in pool.map(measure, args)]
        return dict(selected=selected, rows=rows, setup_search=ready-start,
                    cpu=sfx.cpu()-start, wall=time.monotonic()-wall)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
