"""Synthesize byte expressions from previously discovered failed lags."""
import argparse
import json
from optimality import incumbent
import resource
import tempfile
from pathlib import Path

import numpy as np

from residual_search import build, calgary, clock, definitions, digest, elapsed, region, specialize
from residual_check import check
from search import HERE

OPS = {'^': np.bitwise_xor, '+': np.add, '-': np.subtract,
       '&': np.bitwise_and, '|': np.bitwise_or}
SLOTS = (12, 15, 16, 11, 10, 9)


def synthesize(part, width):
    if not 2 <= width <= 255 or len(part) <= 2*width+1:
        raise ValueError('unsupported lag')
    x = np.frombuffer(part, dtype=np.uint8)
    ix = np.linspace(2*width+1, len(x)-1, min(16384, len(x)-2*width-1), dtype=int)
    y = x[ix].astype(np.int32)
    atoms = {f'data[i-{d}]': x[ix-d] for d in
             sorted({1, 2, width-1, width, width+1, 2*width})}
    # Empirical conditional byte cost plus a charge for occupied cells.
    def score(z):
        counts = np.bincount(z)
        joint = np.bincount(256*z.astype(np.int32)+y)
        def mass(c):
            n = c[c > 0]
            return n @ np.log2(n)
        return float(mass(counts)-mass(joint)+2*np.count_nonzero(joint))

    seen = {v.tobytes() for v in atoms.values()}
    beam = atoms
    levels = []
    for _ in range(3):
        candidates = []
        for left, a in beam.items():
            for right, b in atoms.items():
                for op, fn in OPS.items():
                    value = fn(a, b)
                    signature = value.tobytes()
                    if signature in seen or value.min() == value.max():
                        continue
                    seen.add(signature)
                    candidates.append((score(value), f'({left}{op}{right})', value))
        if not candidates:
            break
        best = sorted(candidates, key=lambda t: t[:2])[:6]
        levels.append(dict(tested=len(candidates), leaders=[(s,e) for s,e,_ in best]))
        beam = {e:v for _,e,v in best}
    return levels


def generate(data, screen, count, paired=False):
    _, header = specialize(data, screen, 'failed')
    log = []
    for row in screen:
        if not row.get('failed'):
            continue
        start, size, w = row['start'], row['size'], row['width']
        levels = synthesize(data[start:start+size], w)
        log.append(dict(start=start, width=w, levels=levels))
        # One leader per depth. The independent baseline still runs at the boundary.
        lines = [f'    if (i-{start}u < {size}u && i >= {start+2*w+1}u) {{']
        slots = (5, 6, 7) if paired else SLOTS
        for slot, level in zip(slots[:count], reversed(levels)):
            value = f'255u & {level["leaders"][0][1]}'
            if paired:
                value = f'(data[i-{w}] << 8) | ({value})'
            lines.append(f'        h[{slot}]={value};')
        lines.append('    }')
        header = header.replace('\n}\n#ifndef ENCODE', '\n'+'\n'.join(lines)+'\n}\n#ifndef ENCODE')
    return header, log


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('target', type=Path)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    begin = clock()
    data = calgary(args.target)
    prior = json.loads((HERE/'residual.json').read_text())
    control = check(prior)
    if digest(data) != prior['target']:
        raise ValueError('unmatched discovery receipt')
    args.out.mkdir()
    cfg = definitions((1, 3), *region(data)) + ['-DRESIDUAL', '-I.']
    header, log = generate(data, prior['screen'], 3)
    paired, _ = generate(data, prior['screen'], 3, paired=True)
    report = dict(target=digest(data), search=log, synthesis=elapsed(begin), rows=[])
    baseline = specialize(data, prior['screen'], 'failed')[1]
    for name, code in [('control', baseline), ('invent', header), ('paired', paired)]:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'residual.h').write_text(code)
            image, row = build(folder, data, data, 9, False, definitions=cfg)
            row.update(plan=name, header=digest(code.encode()))
            if name == 'control':
                report['matches_prior'] = row['sha'] == control['sha']
            report['rows'].append(row)
            if len(image) < report.get('bytes', 1<<40):
                report.update(bytes=len(image), winner=digest(image))
                (args.out/'winner.run').write_bytes(image)
            report.update(total=elapsed(begin), peak_kib=[
                resource.getrusage(i).ru_maxrss for i in (0,-1)])
            report['optimality'] = incumbent(report)
            (args.out/'invent.json').write_text(json.dumps(report, indent=2)+'\n')
            print(name, len(image), flush=True)


if __name__ == '__main__':
    main()
