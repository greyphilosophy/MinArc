"""Bounded full Calgary composition search. See README for the measured scope."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import regions as r

HERE = Path(__file__).resolve().parent


def setting(i):
    return ('compose', i >> 2, (i >> 1) & 1, i & 1)


def adapter(i, picture, geo_size, main_size):
    def adapt(code):
        code = r.adapter(setting(i), 2, main_size + geo_size, 0)(code)
        code = r.once(code, '#include "numeric.h"', '#include "composition.h"')
        code = r.once(code, 'geo::run(output+dst,bbStart+5702);', 'geo::run(output+dst,packet);')
        code = r.once(code, '    Der e;', f'    cursor={geo_size}; Der e;')
        return ('#define MINARC_MULTISCALE\n' if picture else '') + code

    return adapt


def prior():
    return json.loads((HERE / 'regions.json').read_text())


def search(w, archive, calgary, trace):
    start = r.clock()
    report = dict(streams=[], pairs=[])
    if trace is None:
        t = r.clock()
        cap = w / 'capture'
        cap.mkdir()
        src, _ = r.rec.unpack(archive, cap)
        r.rec.capture(cap, src, dict(r.cases(calgary))['calgary-solid'])
        trace = cap / 'bits'
        report['capture'] = r.elapsed(t)
    target, src, side, report['prepare'] = r.prepare(w, archive, calgary, trace)
    main = (w / 'neither.bin').read_bytes()
    report['main'] = len(main)
    report['common_sha256'] = r.digest(main + side)
    streams = []
    for mode in [setting(i) for i in range(8)] + ['wide', 'multi']:
        data = (calgary / ('pic' if isinstance(mode, str) else 'geo')).read_bytes()
        stream, cost = r.encode(w, mode, data)
        streams.append(stream)
        report['streams'].append(cost)
    best = None
    for picture, pic in enumerate(streams[8:]):
        for i, geo in enumerate(streams[:8]):
            packet = geo + main + side + pic
            blob, meta = r.rec.build(w, src, 0, packet, adapter(i, picture, len(geo), len(main)))
            extra = 4800 * (i & 1)
            rows = []
            for mixed in (False, True):
                image, row = r.rec.wrap(w / '0', blob, len(packet) - extra, 3,
                                        r.normalize, mixed=mixed, extra=extra)
                row.update(mixed=mixed, total=len(image), sha256=r.digest(image))
                rows.append(row)
                if best is None or len(image) < len(best):
                    best = image
            report['pairs'].append(dict(geo=i, picture=picture, extra=extra, inner=r.digest(blob),
                                        packet=r.digest(packet), rows=rows, **meta))
            print(i, picture, [x['total'] for x in rows], flush=True, file=sys.stderr)
    n, index, sha = min(r.prices(report['pairs']))
    if (n, sha) != (len(best), r.digest(best)):
        raise ValueError('selection mismatch')
    report.update(index=index, search=r.elapsed(start))
    return report, best, target


def schedule():
    import re

    header = (HERE / 'composition.h').read_text()
    plan = header.split('Span plan[]={', 1)[1].split('};', 1)[0]
    spans = [tuple(map(int, m)) for m in re.findall(r'\{(-?\d+),(\d+),(\d+)\}', plan)]
    if len(spans) != 60:
        raise ValueError('incomplete segment plan')
    return spans


def certificate(report):
    old = prior()
    pairs, streams = report['pairs'], report['streams']
    if len(pairs) != 16 or len(streams) != 10 or report['prepare']['trace'] != r.TRACE:
        raise ValueError('incomplete search or wrong trace')
    if report['common_sha256'] != '61572a8a2192305d680dcdb466028001cfb7568022b44c22eed47af402941f04':
        raise ValueError('base stream mismatch')
    if report['main'] != old['pairs'][-1]['main'] or streams[8]['sha256'] != old['streams'][9]['sha256']:
        raise ValueError('incorrect control streams')

    def nat(v):
        if type(v) is not int or v < 0 or v >= 2**32:
            raise ValueError('invalid cost')
        return str(v)

    rows = []
    for j, pair in enumerate(pairs):
        picture, g = divmod(j, 8)
        extra = 4800 * (g % 2)
        if (pair['geo'], pair['picture'], pair['extra']) != (g, picture, extra):
            raise ValueError('schedule or placement')
        if [v['mixed'] for v in pair['rows']] != [False, True]:
            raise ValueError('wrapper coverage')
        for v in pair['rows']:
            if type(v['mixed']) is not bool or v['depth'] != 3:
                raise ValueError('wrapper depth')
            parts = [len(rows), report['main'], streams[g]['size'] - extra,
                     streams[8 + picture]['size'], v['compressed'], v['bootstrap'], v['total']]
            if sum(parts[1:-1]) + 5702 != v['total']:
                raise ValueError('component price mismatch')
            rows.append('⟨' + ','.join(map(nat, parts)) + '⟩')
    n, i, _ = min(r.prices(pairs))
    if report['index'] != i or n > old['winner']['total']:
        raise ValueError('candidate did not improve the prior minimum')
    text = r.proof_input(old) + '\n' + (HERE / 'Composition.lean').read_text().removeprefix('import Std')
    spans = [f'({str(x < 0).lower()},{abs(x)},{k},{m})' for x, k, m in schedule()]
    text += '\ndef spans : List (Bool × Nat × Nat × Nat) := [' + ','.join(spans) + ']\n'
    text += '\ndef composedRows : List Composition.Row := [\n' + ',\n'.join(rows) + ']\n'
    text += f"""
theorem spansCover :
    (spans.map (fun s => s.2.1)).sum = 25600 ∧
    (spans.filter (fun s => s.1)).length = 25 ∧
    (spans.filter (fun s => !s.1)).length = 35 ∧
    spans.all (fun (h,n,k,m) => if h then decide (n = 28 ∨ n = 48)
      else decide (0 < n ∧ 0 < k ∧ k ≤ 28 ∧ 16 ≤ m ∧ m ≤ 128)) = true := by decide

theorem compositionCheck :
    Composition.check composedRows {nat(i)} {nat(n)} {nat(old['winner']['total'])} = true := by decide

abbrev ComposedChoice := Sum UnionChoice Composition.Program
def composedCost : ComposedChoice → Nat → Prop
  | .inl p => costOf p
  | .inr p => Composition.realizes composedRows p

theorem composedMinimum :
    (∃ p, composedCost p {n}) ∧ (∀ p, ∃ c, composedCost p c) ∧
    (∀ p c, composedCost p c → {n} ≤ c) := by
  obtain ⟨earlier,⟨w,hw⟩,covered,bound⟩ := Composition.minimum composedRows _ _ _ compositionCheck
  refine ⟨⟨.inr w,hw⟩,?_,?_⟩
  · rintro (p|p)
    · exact regionalMinimum.2.1 p
    · exact covered p
  · rintro (p|p) c h
    · exact Nat.le_trans earlier (regionalMinimum.2.2 p c h)
    · exact bound p c h
"""
    return text


def prove(report):
    t = r.clock()
    subprocess.run(['lean', '-j1', '-DwarningAsError=true', '--stdin'],
                   input=certificate(report), text=True, check=True)
    return r.elapsed(t)


def validate(report):
    n, index, sha = min(r.prices(report['pairs']))
    winner = report['winner']
    if (winner['total'], report['index'], winner['sha256']) != (n, index, sha):
        raise ValueError('incorrect image')
    if winner['output_sha256'] != prior()['winner']['output_sha256'] or winner['output_bytes'] != 3141622:
        raise ValueError('incorrect output')
    if report['cpu_seconds'] != costs(report):
        raise ValueError('incorrect CPU accounting')


def costs(report):
    selection = report['search']['cpu_s']
    proof = report['proof']['cpu_s']
    replay = report['winner']['replay']['cpu_s']
    capture = r.prior()['capture']
    cached = 0 if 'capture' in report else round(
        sum(capture[phase]['cpu_s'] for phase in ('prepare', 'build', 'trace')), 6
    )
    return dict(search=selection, proof=proof, replay=replay, prior_capture=cached,
                total=round(selection + proof + replay + cached, 6))


def bench(w, args):
    report, image, target = search(w, args.archive, args.calgary, args.trace)
    report['proof'] = prove(report)
    report['winner'] = dict(sha256=r.digest(image), total=len(image))
    r.replay(image, report['winner'], target)
    report['cpu_seconds'] = costs(report)
    validate(report)
    r.s.write(args.output, image)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    check = commands.add_parser('check')
    check.add_argument('receipt', type=Path)
    bench_cmd = commands.add_parser('bench')
    bench_cmd.add_argument('archive', type=Path)
    bench_cmd.add_argument('calgary', type=Path)
    bench_cmd.add_argument('--trace', type=Path)
    bench_cmd.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'check':
        data = json.loads(args.receipt.read_text())
        validate(data)
        print(prove(data))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            print(json.dumps(bench(Path(tmp).resolve(), args), separators=(',', ':')))
