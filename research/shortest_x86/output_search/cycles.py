"""Follow block regrets, then price every remaining seed for coverage."""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from overlap import trial, select
from compact_search import HERE, calgary, clock, digest, elapsed

SEEDS = (0, 11, 12, 13)
MODES = SEEDS + (14, 15, 16)


def screen(data, trace, out, mode):
    exe = out.resolve()/f'screen-{mode}'
    subprocess.run(['gcc', '-O3', f'-DCYCLE={max(0, mode-10)}',
                    HERE/'cycle_screen.c', '-lm', '-o', exe], check=True)
    run = subprocess.run([exe, trace], input=data, capture_output=True, check=True)
    blocks = list(map(float, run.stderr.split()))
    if len(run.stdout) != len(data)*16 or len(blocks) != (len(data)+65535)//65536:
        raise ValueError('short screen')
    return dict(bits=sum(blocks), blocks=blocks, trace=digest(run.stdout))


def walk(scores):
    # Follow the best repair of each candidate's largest block regret.
    # Restart by joint log loss on closure, including self-loops.
    blocks = {m: scores[m]['blocks'] for m in SEEDS}
    floor = list(map(min, zip(*blocks.values(), strict=True)))
    links = {}
    for m, losses in blocks.items():
        k = max(range(len(floor)), key=lambda i: losses[i]-floor[i])
        links[m] = min(SEEDS, key=lambda j: blocks[j][k])
    order = []
    for m in sorted(SEEDS, key=lambda j: scores[j]['bits']):
        while m not in order:
            order.append(m)
            m = links[m]
    return order, links


def joint(scores):
    """Adjacent block co-wins versus the product of empirical marginals."""
    result = {}
    for m in SEEDS[1:]:
        wins = [x < y for x, y in zip(scores[m]['blocks'], scores[0]['blocks'], strict=True)]
        a, b = sum(wins[:-1]), sum(wins[1:])
        both = sum(x and y for x, y in zip(wins, wins[1:]))
        n = len(wins)-1
        result[str(m)] = dict(wins=sum(wins), pairs=n, both=both,
                              left=a, right=b, excess_numerator=n*both-a*b)
    return result


def main(target, trace, out):
    start = clock()
    data = calgary(target)
    out.mkdir(mode=0o700)
    scores = {m: screen(data, trace, out, m) for m in SEEDS}
    order, links = walk(scores)
    screening = elapsed(start)
    order += [m+3 for m in order if m]
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = {m: pool.submit(trial, data, out, m) for m in order}
        rows = [jobs[m].result() for m in MODES]
    best = select(rows, MODES)
    for row in rows:
        m = row['mode']
        s = scores[m-3 if m >= 14 else m]
        if s['trace'] != row['costs']['trace_sha']:
            raise ValueError('cached and native forecasts differ')
        row['screen'] = s
    report = dict(target=digest(data), order=order, links=links, joint=joint(scores),
                  screening=screening,
                  rows=rows, winner=best['sha'], elapsed=elapsed(start))
    (out/'cycles.json').write_text(json.dumps(report, indent=2)+'\n')


def certificate(report, private=None):
    rows = report['rows']
    best = select(rows, MODES)
    scores = {r['mode']: r['screen'] for r in rows}
    order, links = walk(scores)
    order += [m+3 for m in order if m]
    if (best['sha'] != report['winner'] or order != report['order']
            or joint(scores) != report['joint']
            or {str(m): j for m, j in links.items()} != report['links']):
        raise ValueError('wrong winner or path')
    for r in rows:
        s = r['screen']
        if r['mode'] >= 14 and s != scores[r['mode']-3]:
            raise ValueError('mirrored forecast mismatch')
        if (r['output'] != report['target'] or
                r['bytes'] != r['packet']+r['overhead'] or
                r['overhead'] != r['headers']+r['code']+r['trailer'] or
                s['trace'] != r['costs']['trace_sha'] or
                len(s['blocks']) != 48 or abs(sum(s['blocks'])-s['bits']) > 1e-6):
            raise ValueError('invalid receipt')
        if private:
            image = (private/f"overlap-{r['mode']}.run").read_bytes()
            if len(image) != r['bytes'] or digest(image) != r['sha']:
                raise ValueError('invalid image')
    terms = ', '.join(f"{r['packet']} + {r['overhead']}" for r in rows)
    n = best['bytes']
    return f"""namespace CyclePrice
def prices : List Nat := [{terms}]
theorem minimum : {n} ∈ prices ∧ (∀ x ∈ prices, {n} ≤ x) := by
  simp [prices]
end CyclePrice
"""


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
