"""Exhaustive opt-in search for four parallel experts on Linux x86-64."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile

from . import dual

OPTIONS = ('', '-fno-tree-ter', '-fno-inline')


def measure(data, width):
    return dual.build_plan(data, f'parallel4x{width}', (1, 4, width), verify=False)


def summarize(data, rows):
    # Preserve the complete list of byte counts, in width order, for Lean.
    if [r['width'] for r in rows] != list(range(1, 257)):
        raise ValueError('expected widths 1 through 256 in order')
    prices = []
    for r in rows:
        builds = [r['builds'][k] for k in OPTIONS]
        if (r['experts'] != 4 or r['total'] != min(builds) or
                r['total'] != r['stream'] + r['reader'] or
                r['total'] != r['builds'][r['option']]):
            raise ValueError('inconsistent reader price')
        prices.append([r['width'], r['stream'], *builds])
    size = min(r['total'] for r in rows)
    return dict(input_bytes=len(data), sha256=dual.sfx.sha(data),
                winners=[r['width'] for r in rows if r['total'] == size],
                minimum=size, prices=prices)


def sweep(data, jobs):
    if not 0 < len(data) <= 1 << 26:
        raise ValueError('expected 1 byte through 64 MiB')
    with ThreadPoolExecutor(jobs) as pool:
        rows = list(pool.map(lambda w: measure(data, w)[1], range(1, 257)))
    report = summarize(data, rows)
    # Rebuild and replay all ties without keeping 256 images in memory.
    selected = None
    report['verified'] = []
    for w in report['winners']:
        blob, row = measure(data, w)
        if dual.sfx.sha(blob) != rows[w-1]['sha256']:
            raise ValueError('winner changed on rebuild')
        if selected is None:
            selected = blob
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp)/'winner'
            dual.standalone.write(image, blob)
            dual.replay(image, data)
        report['verified'].append(dict(width=w, sha256=row['sha256'], ram=row['ram']))
    return selected, report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    blob, report = sweep(args.source.read_bytes(), args.jobs)
    if args.output:
        dual.standalone.write(args.output, blob)
    print(json.dumps(report))
