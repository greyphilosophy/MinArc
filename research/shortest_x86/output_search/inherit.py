"""Compare equal-budget searches over raw taps and promoted byte operations."""
import argparse
import json
import resource
import tempfile
from pathlib import Path

from invent import HERE, build, calgary, clock, definitions, digest, elapsed, generate, region


def price(data, code, name, out):
    flags = definitions((1, 3), *region(data)) + ['-DRESIDUAL', '-I.']
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/'residual.h').write_text(code)
        image, row = build(folder, data, data, 9, False, definitions=flags)
    row.update(plan=name, header=digest(code.encode()))
    (out/(name+'.run')).write_bytes(image)
    return row


def run(args):
    start = clock()
    data = calgary(args.target)
    previous = json.loads((HERE/'invent.json').read_text())
    screen = json.loads((HERE/'residual.json').read_text())['screen']
    base, log = generate(data, screen, 3, paired=True)
    if previous['target'] != digest(data) or previous['search'] != json.loads(json.dumps(log)):
        raise ValueError('different parent search')
    args.out.mkdir()
    report = dict(target=digest(data), setup=elapsed(start), rows=[])
    row = price(data, base, 'parent', args.out)
    if row['sha'] != previous['winner']:
        raise ValueError('parent rebuild differs')
    report['rows'].append(row)
    (args.out/'parent.json').write_text(json.dumps(report))
    print(row['bytes'], flush=True)
    from vocabulary_search import extend
    extend(data, screen, base, previous, args.out, report, start, args.library)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('target', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--library', type=Path)
    run(p.parse_args())
