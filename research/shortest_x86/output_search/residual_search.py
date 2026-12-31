"""Learn reversible layouts and causal contexts from output residuals."""
import argparse
import json
from optimality import incumbent
import resource
import sys
import tempfile
from pathlib import Path

from sequence_search import build, calgary, clock, definitions, digest, elapsed, region
from search import HERE

sys.path.insert(0, str(HERE.parents[2]))
from optimization import rediscover as rd


def recall(previous):
    """Import only bounded integer widths. No offsets or generated code."""
    widths = set()
    for part in previous['screen']:
        if part.get('failed'):
            w = part['width']
            if type(w) is not int or not 2 <= w <= 255:
                raise ValueError('invalid remembered width')
            widths.add(w)
    return sorted(widths)


def learn(parts, widths=()):
    rows = []
    offset = 0
    for part in parts:
        # Retest both the losing predictor and its layout at the new location.
        memory = [(((w, c),),) for w in widths for c in (1, 0)]
        result = rd.search(part, memory)
        packet = result.pop('packet')
        if rd.decode(packet) != part:
            raise ValueError('screen mismatch')
        program = result['program']
        if program and program[-1][0][1] == 0:
            width = program[-1][0][0]
            price, parent = min((cost, p) for p, cost in result['ledger']
                                if len(p) == 1 and len(p[0]) == 1 and
                                p[0][0][0] == width and p[0][0][1] != 0)
            result.update(width=width, parent=parent, price=price,
                          failed=price >= result['base'])
        rows.append(dict(result, start=offset, size=len(part)))
        offset += len(part)
    return rows


def specialize(data, rows, mode):
    source = bytearray(data)
    enrich, restore = [], []
    for row in rows:
        if 'width' not in row or (mode == 'failed' and not row['failed']):
            continue
        start, size, w = row['start'], row['size'], row['width']
        if mode == 'layout':
            source[start:start+size] = rd.transform(data[start:start+size], ((w, 0),))
            restore.append(f'''
    {{
        static B tmp[{size}];
        U k={start};
        for (U j=0;j<{w};j++)
            for (U i=j;i<{size};i+={w}) tmp[i]=data[k++];
        for (U i=0;i<{size};i++) data[{start}+i]=tmp[i];
    }}''')
        else:
            # Replace six existing contexts. No additional feature slots.
            enrich.append(f'''
    if (i-{start}u < {size}u && i >= {start+w+1}u) {{
        U up=data[i-{w}], left=data[i-{w+1}], right=data[i-{w-1}];
        U phase=(i-{start}u)%{w};
        h[9]=up;
        h[10]=(up<<8)|a;
        h[11]=(left<<16)|(up<<8)|right;
        h[12]=(phase<<8)|up;
        h[15]=((a-left+up)&255)|(phase<<8);
        h[16]=(a<<16)|(left<<8)|up;
    }}''')
    header = ('static inline void enrich(U *h,U i,U a) {\n' + ''.join(enrich) +
              '\n}\n#ifndef ENCODE\nstatic void restore(void) {\n' +
              ''.join(restore) + '\n}\n#endif\n')
    return bytes(source), header


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--memory', type=Path, help='prior residual.json with failed lags')
    args = parser.parse_args()
    begin = clock()
    data = calgary(args.target)
    parts = [(args.target/line.split()[1]).read_bytes()
             for line in (HERE.parents[1]/'calgary.sha256').read_text().splitlines()]
    if b''.join(parts) != data:
        raise ValueError('input changed')
    args.out.mkdir()
    cfg = definitions((1, 3), *region(data))
    widths = recall(json.loads(args.memory.read_text())) if args.memory else []
    screen = learn(parts, widths)
    report = dict(target=digest(data), size=len(data), screen=screen,
                  discovery=elapsed(begin), rows=[])
    if widths:
        report['memory'] = widths
    for mode in ['control', 'failed', 'joint', 'layout']:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            flags = cfg.copy()
            source = data
            if mode != 'control':
                source, header = specialize(data, screen, mode)
                (folder/'residual.h').write_text(header)
                flags.extend(['-DRESIDUAL', '-I.'])
            image, row = build(folder, data, source, 9, False, definitions=flags)
            report['rows'].append(dict(row, mode=mode))
            if len(image) < report.get('bytes', 1<<40):
                report.update(bytes=len(image), winner=digest(image))
                (args.out/'winner.run').write_bytes(image)
            report.update(total=elapsed(begin),
                          peak_kib=[resource.getrusage(i).ru_maxrss for i in (0,-1)])
            report['optimality'] = incumbent(report)
            (args.out/'residual.json').write_text(json.dumps(report, indent=1)+'\n')
            print(mode, len(image), flush=True)


if __name__ == '__main__':
    main()
