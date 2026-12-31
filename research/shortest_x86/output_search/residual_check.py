"""Audit the bounded measurement ledger and optionally replay the local winner."""
import argparse
import json
from optimality import check_claim
import tempfile
from pathlib import Path

from search import HERE, calgary, digest, verify


def check(report):
    check_claim(report)
    rows = report['rows']
    if [r['mode'] for r in rows] != ['control', 'failed', 'joint', 'layout']:
        raise ValueError('missing or duplicate plan')
    cursor = 0
    for part in report['screen']:
        prices = part['ledger']
        if (part['start'] != cursor or part['size'] <= 0 or
                prices[0] != [[], part['base']] or
                min(prices, key=lambda p: p[1]) != [part['program'], part['bytes']]):
            raise ValueError('screen or segment mismatch')
        cursor += part['size']
        program = part['program']
        if program and program[-1][0][1] == 0:
            width = part['width']
            parents = [(cost, p) for p, cost in prices
                       if len(p) == 1 and len(p[0]) == 1 and
                       p[0][0][0] == width and p[0][0][1] != 0]
            if (not parents or min(parents) != (part['price'], part['parent']) or
                    not 2 <= width <= 255 or program[-1] != [[width, 0]] or
                    part['failed'] != (part['price'] >= part['base'])):
                raise ValueError('unsubstantiated transfer')
        elif 'width' in part:
            raise ValueError('unexpected transfer')
    if len(report['screen']) != 14 or cursor != report['size']:
        raise ValueError('coverage')
    for row in rows:
        if (row['output'] != report['target'] or row['source'] != cursor or
                min(row['packet'], row['overhead']) <= 0 or
                row['packet'] + row['overhead'] != row['bytes']):
            raise ValueError('cost or replay mismatch')
    best = min(rows, key=lambda r: r['bytes'])
    if (best['bytes'], best['sha']) != (report['bytes'], report['winner']):
        raise ValueError('incorrect incumbent')
    return best


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ledger', type=Path, default=HERE/'residual.json')
    parser.add_argument('--replay', nargs=2, type=Path, metavar=('CALGARY', 'LOCAL_IMAGE'))
    args = parser.parse_args()
    report = json.loads(args.ledger.read_text())
    best = check(report)
    if args.replay:
        folder, image = args.replay
        data, blob = calgary(folder), image.read_bytes()
        if (digest(blob) != best['sha'] or len(blob) != best['bytes'] or
                digest(data) != best['output']):
            raise ValueError('mismatched replay input')
        with tempfile.TemporaryDirectory() as tmp:
            print(verify(blob, data, Path(tmp)))
    print(best['mode'], best['bytes'], best['sha'])
