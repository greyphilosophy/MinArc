"""Find distant near-copies from bytes alone. Rows are (start, length, lag)."""
from collections import defaultdict


def discover(data):
    # Index one side sparsely, probe every alignment on the other side.
    seeds = defaultdict(list)
    for i in range(0, len(data)-15, 16):
        key = data[i:i+16]
        if len(seeds[key]) < 5:
            seeds[key].append(i)
    runs = {}
    proposals = []

    def finish(lag, lo, hi):
        if hi-lo < 128:
            return
        while lo and data[lo-1] == data[lo-1+lag]:
            lo -= 1
        while hi+lag < len(data) and data[hi] == data[hi+lag]:
            hi += 1
        errors = sum(x != y for x, y in zip(data[lo:hi], data[lo+lag:hi+lag]))
        if errors*16 <= hi-lo:
            proposals.append((lo, hi-lo, lag))

    for j in range(len(data)-15):
        hits = seeds.get(data[j:j+16], ())
        if len(hits) == 5:
            continue
        for i in hits:
            lag = j-i
            if lag < 128:
                continue
            lo, hi = runs.get(lag, (i, i))
            if i-hi > 48:
                finish(lag, lo, hi)
                lo = i
            runs[lag] = lo, i+16
    for lag, span in runs.items():
        finish(lag, *span)
    chosen = []
    end = 0
    for i, n, lag in sorted(proposals, key=lambda r: (r[0], -r[1])):
        if i >= end:
            chosen.append((i, n, lag))
            end = i+n
    return chosen


def progressions(rows):
    from itertools import combinations
    for k, a in enumerate(rows):
        for b, c in combinations(rows[k+1:k+9], 2):
            widths = (a[1], b[1], c[1])
            if max(widths)-min(widths) <= max(8, min(widths)//32) and a[2]+c[2] == 2*b[2]:
                yield a[2], b[2]-a[2], [a, b, c]


def transform(data, rows, inverse=False):
    out = bytearray(data)
    for start, size, lag in reversed(rows) if inverse else rows:
        span = range(start, start+size)
        for i in reversed(span) if inverse else span:
            out[i] ^= out[i+lag]
    return bytes(out)


def choose(rows):
    return min(rows, key=lambda row: row['bytes'])


def reader(group):
    lag, step, rows = group
    starts = ','.join(str(i) for i, _, _ in reversed(rows))
    width = min(n for _, n, _ in rows)
    return f"""
    static const U starts[] = {{{starts}}};
    for (U j=0; j<3; ++j)
        for (U k={width}; k--; ) {{
            U i=starts[j]+k;
            data[i]^=data[i+{lag}+(2-j)*({step})];
        }}
"""


def inherited(data):
    from invent import generate, HERE
    from vocabulary_search import discover as rank, neighbor_header
    import json
    screen = json.loads((HERE/'residual.json').read_text())['screen']
    previous = json.loads((HERE/'inherit.json').read_text())
    base, _ = generate(data, screen, 3, paired=True)
    row, = [r for r in screen if r.get('failed')]
    w, offset, size = row['width'], row['start'], row['size']
    taps = sorted({1,2,w-1,w,w+1,2*w})
    best = rank(data[offset:offset+size], taps, previous['library'])
    return neighbor_header(base, best, offset, size, w, taps)

def main():
    import argparse
    import json
    import resource
    import tempfile
    from pathlib import Path
    from predict import build, calgary, clock, digest, elapsed, HERE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--inherited', action='store_true',
                        help='benchmark against the pinned Calgary warm-neighbor reader')
    args = parser.parse_args()
    start = clock()
    data = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if not 0 < len(data) < 1 << 24:
        parser.error('expected 1..16777215 bytes')
    args.out.mkdir()
    rows = discover(data)
    groups = list(progressions(rows))
    report = dict(target=digest(data), matches=len(rows), groups=groups,
                  discovery=elapsed(start), rows=[])
    print(groups[:3], flush=True)
    flags = []
    header = 'static void restore(void) {\n}\n'
    if args.inherited:
        from invent import definitions, region
        parent = json.loads((HERE/'inherit.json').read_text())
        if report['target'] != parent['target']:
            parser.error('inherited control requires the Calgary manifest')
        header = inherited(data)
        flags = definitions((1, 3), *region(data))
    else:
        header = '#define enrich(h,i,a) ((void)0)\n#ifndef ENCODE\n'+header+'#endif\n'
    offers = [('control', None)]
    if groups:
        offers.append(('affine', max(groups, key=lambda g: min(n for _, n, _ in g[2]))))
    for name, group in offers:
        source, code = data, header
        if group:
            width = min(n for _, n, _ in group[2])
            plan = [(i, width, lag) for i, _, lag in group[2]]
            source = transform(data, plan)
            if transform(source, plan, True) != data:
                raise ValueError('inverse')
            code = header.replace('restore(void) {', 'restore(void) {'+reader(group))
            report['plan'] = plan
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'residual.h').write_text(code)
            image, result = build(folder, data, source, 9, False,
                                  definitions=flags+['-DRESIDUAL','-I.'])
        if args.inherited and not group and result['sha'] != choose(parent['rows'])['sha']:
            raise ValueError('inherited reader changed')
        (args.out/(name+'.run')).write_bytes(image)
        result['plan'] = name
        report['rows'].append(result)
        report['best'] = choose(report['rows'])['plan']
        report['total'] = elapsed(start)
        report['peak_kib'] = [resource.getrusage(w).ru_maxrss for w in (0,-1)]
        (args.out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(name, result['bytes'], flush=True)


if __name__ == '__main__':
    main()
