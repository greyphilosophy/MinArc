"""Screen a finite prefix tree, then exhaustively price its native readers."""
import json
import subprocess
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from overlap import trial, select
from compact_search import run_case, HERE, calgary, digest, clock, elapsed

MODES = (0, 8, 9, 10)


def screen(data, trace, out, depth):
    exe = out.resolve()/f'screen-{depth}'
    subprocess.run(['gcc', '-O3', f'-DDEPTH={depth}', HERE/'levin_screen.c',
                    '-lm', '-o', exe], check=True)
    run = subprocess.run([exe, trace], input=data, capture_output=True, check=True)
    if len(run.stdout) != len(data)*16:
        raise ValueError('short screen')
    return dict(bits=float(run.stderr), trace=digest(run.stdout))


def main(target, trace, out):
    start = clock()
    data = calgary(target) if target.is_dir() else target.read_bytes()
    if not 0 < len(data) < 1 << 24:
        raise ValueError('invalid input size')
    out.mkdir(mode=0o700)
    capture = None
    if trace == Path('-'):
        capture = run_case(data, out, True, True)
        trace = out/'aug-shared.trace'
    screen_start = clock()
    scores = {mode: screen(data, trace, out, depth)
              for depth, mode in enumerate(MODES)}
    order = sorted(MODES, key=lambda m: scores[m]['bits'])
    screening = elapsed(screen_start) if capture else elapsed(start)
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = {m: pool.submit(trial, data, out, m) for m in order}
        rows = [jobs[m].result() for m in MODES]
    best = select(rows, MODES)
    for row in rows:
        s = scores[row['mode']]
        if s['trace'] != row['costs']['trace_sha']:
            raise ValueError('cached and native forecasts differ')
        row['screen'] = s
        row['max_overhead_to_win'] = rows[0]['bytes']-1-row['packet']
    report = dict(target=digest(data), order=order, screening=screening,
                  rows=rows, winner=best['sha'], elapsed=elapsed(start))
    if capture:
        report['capture'] = capture
    (out/'levin.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
