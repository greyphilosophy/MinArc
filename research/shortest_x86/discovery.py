"""Discover and price complete Calgary programs, with composition as control."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import composition as c
import regions as r

HERE = Path(__file__).resolve().parent
SPATIAL = [None] + [(2**i, 2*i) for i in (2, 3, 4)]


def previous():
    return json.loads((HERE / 'composition.json').read_text())


def learn(w, raw, law):
    t = r.clock()
    tool = r.s.backend().tool
    tool(w, 'g++', '-O3', '-ffp-contract=off', f'-DLAW={law}',
         HERE / 'discover_plan.cpp', '-o', 'plan')
    spans = [list(map(int, line.split())) for line in tool(w, './plan', data=raw).splitlines()]
    valid_plan(spans)
    return dict(law=law, spans=spans, timing=r.elapsed(t))


def valid_plan(spans):
    it = iter(spans)
    for i in range(25):
        h = 28 if i == 23 else 48
        if next(it, None) != [-h, 0, 0]:
            raise ValueError('header layout')
        left = (736 if i == 24 else 320 if i % 3 == 2 else 1394) - h
        for j in range(2):
            n, order, memory = next(it, [0, 0, 0])
            if (any(type(x) is not int for x in (n, order, memory)) or not 64 <= n <= left
                    or order not in (6, 12, 20, 28) or memory not in (16, 32, 64, 128)):
                raise ValueError('predictor')
            left -= n
            if not left:
                break
            if j or n % 128 != 64:
                raise ValueError('cut')
    if next(it, None) is not None:
        raise ValueError('extra span')


def config(w, plans, g):
    law, learned = divmod(g, 2)
    defs = [f'LAW {law}']
    if learned:
        defs.append('DISCOVERY_PLAN 1')
        entries = ','.join('{%d,%d,%d}' % tuple(s) for s in plans[law]['spans'])
        (w / 'learned.inc').write_text('static constexpr Span plan[]={' + entries + '};\n')
    return defs


def neighborhood(j):
    if not j:
        return []
    row, shift = SPATIAL[j]
    return [f'DISCOVERY_ROW {row}', f'DISCOVERY_SHIFT {shift}']


def stream(w, raw, mode, defs):
    t = r.clock()
    tool = r.s.backend().tool
    opts = ['g++', '-ffp-contract=off', '-I', str(w), *r.flags(mode),
            *['-D' + d.replace(' ', '=') for d in defs], HERE / 'region_codec.cpp', '-o', 'codec']
    tool(w, *opts, '-O3', '-DENCODE_REGION')
    b = tool(w, './codec', data=raw)
    tool(w, *opts, '-Oz')
    if tool(w, './codec', data=b) != raw:
        raise ValueError(f'stream mismatch {defs}')
    return b, dict(size=len(b), sha256=r.digest(b), timing=r.elapsed(t))


def seed_masks():
    values = (HERE / 'prefix.c').read_text().split('Z masks[]={', 1)[1].split('};', 1)[0]
    return [int(x.strip(), 0) for x in values.split(',')]


def masks(front):
    # Bit planes let one popcount score a specific lag bit over every
    # eligible byte. Use absolute covariance so inverse correlations count.
    planes = [int.from_bytes(front.translate(bytes((x >> i) & 1 for x in range(256))),
                             'little') for i in range(8)]
    n = len(front) - 8
    if n <= 0:
        raise ValueError('short prefix')
    keep = (1 << (8*n)) - 1
    targets = [x >> 64 for x in planes]
    history = [(x >> (8*lag)) & keep for lag in reversed(range(8)) for x in planes]
    basis = seed_masks()
    yield basis
    ranked = []
    for y in targets:
        ny = y.bit_count()
        scores = [abs(n * (x & y).bit_count() - ny * x.bit_count()) for x in history]
        ranked.append(sorted(range(64), key=lambda i: -scores[i]))
    for width in (4, 12):
        bank = basis.copy()
        for i, order in enumerate(ranked):
            bank[24+i] = sum(1 << bit for bit in order[:width])
        yield bank


def prices(d):
    return [(v['total'], 3*i+j, v['sha256']) for i, p in enumerate(d['pairs'])
            for j, v in enumerate(p['rows'])]


def search(w, archive, calgary, trace):
    t = r.clock()
    d = dict(streams=[], pairs=[])
    if trace is None:
        begin = r.clock()
        cap = w / 'capture'
        cap.mkdir()
        source, _ = r.rec.unpack(archive, cap)
        r.rec.capture(cap, source, dict(r.cases(calgary))['calgary-solid'])
        trace = cap / 'bits'
        d['capture'] = r.elapsed(begin)
    target, src, side, d['prepare'] = r.prepare(w, archive, calgary, trace)
    main = (w / 'neither.bin').read_bytes()
    d.update(main=len(main), common_sha256=r.digest(main+side))
    raw = (calgary / 'geo').read_bytes()
    plans = d['plans'] = [learn(w, raw, law) for law in range(3)]
    streams = []
    for i in range(10):
        if i < 6:
            b, info = stream(w, raw, c.setting(7), config(w, plans, i))
        else:
            b, info = stream(w, (calgary / 'pic').read_bytes(), 'multi', neighborhood(i-6))
        streams.append(b)
        d['streams'].append(info)
        print('stream', i, len(b), file=sys.stderr, flush=True)
    best = None
    for j, pic in enumerate(streams[6:]):
        for g, geo in enumerate(streams[:6]):
            defs = config(w, plans, g) + neighborhood(j)
            header = ''.join('#define ' + line + '\n' for line in defs)
            adapt = c.adapter(7, 1, len(geo), len(main))
            packet = geo + main + side + pic
            blob, meta = r.rec.build(w, src, 0, packet, lambda code: header + adapt(code))
            folder = w / '0'
            rows = []
            prefix = r.normalize(blob[:-len(packet)]) + geo[:4800]
            for m, bank in enumerate(masks(prefix)):
                if m:
                    values = ','.join(hex(v)+'ul' for v in bank)
                    (folder / 'masks.inc').write_text('static const Z masks[]={' + values + '};\n')
                image, row = r.rec.wrap(folder, blob, len(packet)-4800, 3, r.normalize,
                                        mixed=True, extra=4800, custom_masks=bool(m))
                row.update(mask=m, learned=bank[24:], total=len(image), sha256=r.digest(image))
                rows.append(row)
                if best is None or len(image) < len(best):
                    best = image
            d['pairs'].append(dict(geo=g, picture=j, inner=r.digest(blob),
                                   packet=r.digest(packet), rows=rows, **meta))
            print('prices', j, g, [v['total'] for v in rows], file=sys.stderr, flush=True)
    n, index, sha = min(prices(d))
    if (n, sha) != (len(best), r.digest(best)):
        raise ValueError('selection')
    d.update(index=index, search=r.elapsed(t))
    return d, best, target


def plan_proof(i, plan):
    valid_plan(plan)
    # Bind each header and its one or two immediately following runs.
    records = []
    for n, k, m in plan:
        if n < 0:
            records.append((-n, []))
        else:
            records[-1][1].append(f'({n},{k},{m})')
    values = [f"({h},[{','.join(v)}])" for h, v in records]
    return f"""
def plan{i} : List (Nat × List (Nat × Nat × Nat)) := [{','.join(values)}]
theorem validPlan{i} : Discovery.valid plan{i} = true := by decide
"""


def certificate(d):
    old = previous()
    if (d['main'], d['common_sha256'], d['prepare']['trace']) != (
        old['main'], old['common_sha256'], r.TRACE
    ):
        raise ValueError('wrong common streams')
    if len(d['pairs']) != 24 or len(d['streams']) != 10 or len(d['plans']) != 3:
        raise ValueError('incomplete grammar')
    if d['pairs'][0]['rows'][0]['sha256'] != old['winner']['sha256']:
        raise ValueError('control changed')
    text = c.certificate(old) + '\n' + (HERE / 'Discovery.lean').read_text().removeprefix('import Std')
    for i, plan in enumerate(d['plans']):
        if plan['law'] != i:
            raise ValueError('law order')
        text += plan_proof(i, plan['spans'])
    rows = []
    for i, pair in enumerate(d['pairs']):
        j, g = divmod(i, 6)
        if (pair['geo'], pair['picture']) != (g, j) or len(pair['rows']) != 3:
            raise ValueError('incorrect route')
        for m, v in enumerate(pair['rows']):
            if v['depth'] != 3 or v['mask'] != m:
                raise ValueError('incorrect wrapper')
            bank = v['learned']
            if len(bank) != 8 or any(type(x) is not int or not 0 <= x < 2**64 for x in bank):
                raise ValueError('invalid masks')
            if not m and bank != seed_masks()[24:]:
                raise ValueError('incorrect seed masks')
            if m and any(x.bit_count() != (4 if m == 1 else 12) for x in bank):
                raise ValueError('mask popcount')
            parts = [len(rows), d['main'], d['streams'][g]['size']-4800,
                     d['streams'][6+j]['size'], v['compressed'], v['bootstrap'], v['total']]
            if any(type(x) is not int or not 0 <= x < 2**32 for x in parts):
                raise ValueError('invalid price')
            if sum(parts[1:-1])+5702 != parts[-1]:
                raise ValueError('incorrect total')
            rows.append('⟨'+','.join(map(str, parts))+'⟩')
    n, i, _ = min(prices(d))
    if d['index'] != i:
        raise ValueError('incorrect winner')
    text += '\ndef discoveredRows : List Discovery.Row := [\n' + ',\n'.join(rows) + ']\n'
    return text + f"""
theorem discoveryCheck :
    Discovery.check discoveredRows {i} {n} {old['winner']['total']} = true := by decide

abbrev DiscoveredChoice := Sum ComposedChoice Discovery.Program
def discoveredCost : DiscoveredChoice → Nat → Prop
  | .inl p => composedCost p
  | .inr p => Discovery.realizes discoveredRows p

theorem discoveryMinimum :
    (∃ p, discoveredCost p {n}) ∧ (∀ p, ∃ c, discoveredCost p c) ∧
    (∀ p c, discoveredCost p c → {n} ≤ c) := by
  obtain ⟨earlier,⟨w,hw⟩,covered,bound⟩ := Discovery.minimum discoveredRows _ _ _ discoveryCheck
  refine ⟨⟨.inr w,hw⟩,?_,?_⟩
  · rintro (p|p)
    · exact composedMinimum.2.1 p
    · exact covered p
  · rintro (p|p) c h
    · exact Nat.le_trans earlier (composedMinimum.2.2 p c h)
    · exact bound p c h
"""


def prove(d):
    t = r.clock()
    subprocess.run(['lean', '-j1', '-DwarningAsError=true', '--stdin'],
                   input=certificate(d), text=True, check=True)
    return r.elapsed(t)


def validate(d):
    n, i, sha = min(prices(d))
    w = d['winner']
    if (d['index'], w['total'], w['sha256']) != (i, n, sha):
        raise ValueError('selection mismatch')
    if w['output_sha256'] != previous()['winner']['output_sha256'] or w['output_bytes'] != 3141622:
        raise ValueError('wrong reconstruction')
    if d['cpu_seconds'] != c.costs(d):
        raise ValueError('timing mismatch')


def bench(w, args):
    d, image, target = search(w, args.archive, args.calgary, args.trace)
    d['proof'] = prove(d)
    d['winner'] = dict(sha256=r.digest(image), total=len(image))
    r.replay(image, d['winner'], target)
    d['cpu_seconds'] = c.costs(d)
    validate(d)
    r.s.write(args.output, image)
    return d


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    check = commands.add_parser('check')
    check.add_argument('receipt', type=Path)
    run = commands.add_parser('bench')
    run.add_argument('archive', type=Path)
    run.add_argument('calgary', type=Path)
    run.add_argument('--trace', type=Path)
    run.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'check':
        data = json.loads(args.receipt.read_text())
        validate(data)
        print(prove(data))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(bench(Path(tmp).resolve(), args), separators=(',', ':')))
