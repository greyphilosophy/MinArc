"""Typed-by-construction expression trees. Never execute receipt text."""
import ast
import collections
import json
from optimality import incumbent
import random
import resource
import numpy as np
from inherit import clock, elapsed, price

OPS = {'+': np.add, '-': np.subtract, '^': np.bitwise_xor,
       '|': np.bitwise_or, '&': np.bitwise_and}


def parse(text, taps):
    def walk(t):
        if isinstance(t, ast.Subscript):
            return taps.index(int(ast.unparse(t).split(' - ')[1][:-1]))
        op = {ast.Add: '+', ast.Sub: '-', ast.BitXor: '^',
              ast.BitOr: '|', ast.BitAnd: '&'}[type(t.op)]
        return (op, walk(t.left), walk(t.right))
    return walk(ast.parse(text, mode='eval').body)


def fold(t, leaves, combine):
    if isinstance(t, int):
        return leaves[t]
    return combine(t[0], fold(t[1], leaves, combine), fold(t[2], leaves, combine))


def render(t, taps):
    return fold(t, [f'data[i-{d}]' for d in taps], lambda op,a,b: f'({a}{op}{b})')


def promote(levels, taps):
    counts = collections.Counter()
    def visit(t):
        if not isinstance(t, int):
            counts[t] += 1
            visit(t[1])
            visit(t[2])
    leaders = []
    for level in levels:
        for i, (_, expr) in enumerate(level['leaders']):
            t = parse(expr, taps)
            visit(t)
            if i == 0:
                leaders.append(t)
    return list(dict.fromkeys(leaders + [t for t,n in counts.items() if n >= 2]))


def discover(part, taps, library):
    x = np.frombuffer(part, dtype=np.uint8)
    ix = np.linspace(max(taps)+1, len(x)-1, 8192, dtype=int)
    leaves = [x[ix-d] for d in taps]
    y = x[ix].astype(int)
    pool = list(range(len(taps))) + library
    rng = random.Random(129)
    seen = {v.tobytes() for v in leaves}
    for prior in library:
        seen.add(fold(prior, leaves, lambda o,l,r: OPS[o](l,r)).tobytes())
    ranked = []
    def mass(a):
        c = np.bincount(a)
        n = c[c>0]
        return n @ np.log2(n)
    for _ in range(20000):
        op = rng.choice(list(OPS))
        a,b = rng.choices(pool,k=2)
        if library and not (a in library or b in library):
            continue
        t = (op,a,b)
        value = fold(t, leaves, lambda o,l,r: OPS[o](l,r))
        key = value.tobytes()
        if key in seen or value.min() == value.max():
            continue
        seen.add(key)
        cost = len(render(t,taps))
        ranked.append((float(mass(value)-mass(256*value.astype(int)+y)+cost),t))
        if len(ranked) == 64:
            pool += [t for _,t in sorted(ranked,key=lambda r:r[0])[:8]]
        if len(ranked) == 256:
            break
    if len(ranked) != 256:
        raise ValueError('insufficient distinct programs')
    return sorted(ranked,key=lambda r:r[0])[:3]


def validate(tree, depth=0):
    if type(tree) is int and 0 <= tree < 6:
        return
    if depth >= 12 or not isinstance(tree, list) or len(tree) != 3 or tree[0] not in OPS:
        raise ValueError('invalid expression')
    for child in tree[1:]:
        validate(child, depth+1)


def evolve(report, lib):
    best = min(report['rows'], key=lambda r:r['bytes'])
    if best['plan'] == 'parent':
        return lib
    # Promote a bundle only after paying for all its code. Bound memory.
    trees = [tree for _,tree in report['search'][best['plan'].split('_')[0]]['best']]
    retained = []
    for t in json.loads(json.dumps(trees+lib)):
        try:
            validate(t)
        except ValueError:
            continue
        if t not in retained:
            retained.append(t)
    return retained[:16]


def extend(data, screen, base, previous, out, report, start, memory=None):
    row, = [r for r in screen if r.get('failed')]
    w, offset, size = row['width'], row['start'], row['size']
    taps = sorted({1,2,w-1,w,w+1,2*w})
    report['search'] = {}
    for mode in ('cold','warm'):
        tick = clock()
        lib = []
        if mode == 'warm':
            path = out/'library.json'
            path.write_text(memory.read_text() if memory else
                            json.dumps(promote(previous['search'][0]['levels'], taps)))
            lib = json.loads(path.read_text())
            if not 1 <= len(lib) <= 16:
                raise ValueError('library size')
            for tree in lib:
                validate(tree)
            report['library'] = lib
            report['library_bytes'] = path.stat().st_size
        best = discover(data[offset:offset+size], taps, lib)
        lines = [f'    if (i-{offset}u < {size}u && i >= {offset+2*w+1}u) {{']
        for slot, (_, tree) in zip((6,8,13), best):
            lines.append(f'        h[{slot}]=(data[i-{w}]<<8) | (255u & {render(tree,taps)});')
        lines.append('    }')
        code = base.replace('\n}\n#ifndef ENCODE','\n'+'\n'.join(lines)+'\n}\n#ifndef ENCODE')
        report['search'][mode] = dict(best=best, scored=256, setup=elapsed(tick))
        result = price(data, code, mode, out)
        report['rows'].append(result)
        print(mode, result['bytes'], flush=True)
    diversify(data, screen, base, report, out)
    winner = min(report['rows'], key=lambda r:r['bytes'])
    next_path = out/'next.json'
    next_path.write_text(json.dumps(evolve(report, lib)))
    report['next_bytes'] = next_path.stat().st_size
    report.update(winner=winner['sha'], bytes=winner['bytes'], total=elapsed(start),
                  peak_kib=[resource.getrusage(i).ru_maxrss for i in (0,-1)])
    report['optimality'] = incumbent(report)
    (out/'inherit.json').write_text(json.dumps(report,indent=2)+'\n')


def neighbor_header(base, best, offset, size, w, taps):
    lines = [f'    if (i-{offset}u < {size}u && i >= {offset+2*w+1}u) {{']
    for slot, d, (_, tree) in zip((8,13,14), (w-1,w+1,2*w), best):
        lines.append(f'        h[{slot}]=(data[i-{d}]<<8) | (255u & {render(tree,taps)});')
    lines.append('    }')
    return base.replace('\n}\n#ifndef ENCODE','\n'+'\n'.join(lines)+'\n}\n#ifndef ENCODE')


def diversify(data, screen, base, report, out):
    row, = [r for r in screen if r.get('failed')]
    w, offset, size = row['width'], row['start'], row['size']
    taps = sorted({1,2,w-1,w,w+1,2*w})
    for mode in ('cold', 'warm'):
        best = report['search'][mode]['best']
        code = neighbor_header(base, best, offset, size, w, taps)
        result = price(data, code, mode+'_neighbor', out)
        report['rows'].append(result)
        print(result['plan'], result['bytes'], flush=True)
