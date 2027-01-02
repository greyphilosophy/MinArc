"""Bounded four-byte phrase search over a frozen neural loss trace."""
from array import array
from collections import Counter
from itertools import accumulate
from math import log2
from pathlib import Path
import json

from . import dual


def losses(trace):
    # Integer units of 1/256 bit. Input is native x86 uint16.
    values = array('H', trace)
    if len(values) % 8 or 0 in values:
        raise ValueError('bad probabilities')
    table = [0] + [round(256 * log2(65536 / p)) for p in range(1, 65536)]
    it = iter(values)
    return [sum(map(table.__getitem__, group)) for group in zip(*[it]*8)]


def parse(data, costs, dictionary, marker):
    ids = {word: i+1 for i, word in enumerate(dictionary)}
    n = len(data)
    v = [0]*(n+1)
    pick = bytearray(n)
    for i in reversed(range(n)):
        v[i] = costs[i] + v[i+1]
        key = ids.get(data[i:i+4])
        if key and 12*256 + v[i+4] < v[i]:
            v[i] = 12*256 + v[i+4]
            pick[i] = key
    out = bytearray([marker])
    out.extend(b''.join(dictionary))
    usage = Counter()
    i = 0
    while i < n:
        if pick[i]:
            out.extend((marker, pick[i]))
            usage[data[i:i+4]] += 1
            i += 4
        else:
            out.append(data[i])
            if data[i] == marker:
                out.append(0)
            i += 1
    return bytes(out), usage, v[0]


def proposals(data, trace):
    counts = Counter(data)
    marker = min(range(256), key=counts.__getitem__)
    costs = losses(trace)
    if len(costs) != len(data):
        raise ValueError('trace mismatch')
    for i, c in enumerate(data):
        if c == marker:
            costs[i] += 8*256
    prefix = list(accumulate(costs, initial=0))
    scores = Counter()
    for i in range(len(data)-3):
        scores[data[i:i+4]] += max(0, prefix[i+4]-prefix[i]-12*256)
    if len(scores) < 16:
        return
    ranked = [w for w, _ in scores.most_common(64)]
    initial = Counter(data[i:i+4] for i in range(len(data)-3))
    words = [w for w, _ in initial.most_common(16)]
    for name in ('frequency', 'residual', 'replace'):
        packed, usage, price = parse(data, costs, words, marker)
        yield name, packed, dict(tokens=sum(usage.values()), proxy_units=price,
                                 prefix_hex=packed[:65].hex())
        if name == 'frequency':
            words = ranked[:16]
        else:
            keep = sorted(words, key=lambda w: usage[w], reverse=True)[:12]
            words = keep + [w for w in ranked if w not in words][:4]


def build(data, name, trace=None, original=None):
    return dual.build_plan(data, name, (1, 32, 27), verify=True, rate64=7,
                           differ=12, guide=(8, 1), phase=(9, 3, 65536),
                           observed=trace, restore=original)


def search(data):
    if not 4 <= len(data) <= 1 << 22:
        raise ValueError('expected 4 bytes to 4 MiB')
    trace = bytearray()
    best, base = build(data, 'plain', trace)
    rows = [base]
    for name, packed, extra in proposals(data, trace):
        blob, row = build(packed, name, original=data)
        rows.append(dict(row, **extra, transformed=len(packed)))
        if len(blob) < len(best):
            best = blob
    return best, dict(input_sha256=dual.sfx.sha(data), input_bytes=len(data),
                      rows=rows, selected=min(rows, key=lambda r: r['total'])['name'])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    image, report = search(args.source.read_bytes())
    if args.output:
        dual.standalone.write(args.output, image)
    print(json.dumps(report, indent=2))
