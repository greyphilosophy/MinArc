"""Joint recipe search inside MinArc's round 10 decoder."""
from pathlib import Path
import json
import subprocess
import frontier as f
from frontier import r, d, c, HERE


def setup(w, corpus, archive, incumbent):
    w.mkdir(exist_ok=True, parents=True)
    target = dict(r.cases(corpus))['calgary-solid']
    src, data = r.rec.unpack(archive, w)
    old = f.selected(f.receipt(10))
    defs = f.numeric(w, f.selected(f.receipt(6))['key'])
    g, _ = d.stream(w, (corpus/'geo').read_bytes(), c.setting(7), defs)
    geo, main, pic = f.split_incumbent(incumbent.read_bytes(), old, g[:4800])
    if geo != g:
        raise ValueError('geo drift')
    (w/'side.bin').write_bytes(data[-5702:])
    patch = f.selected(f.receipt(4))['key']
    key = f.gradient_recipe(f.selected(f.receipt(9))['key'])
    mod = f.patch_adapter(f.signal_reader(key), patch)
    def build(stream, adapter, page=pic, spatial=False):
        view = f.patch_view(patch) + (['FUSION_SPATIAL 1'] if spatial else [])
        return f.build(w, src, stream, adapter, pic=page, spatial=view,
                       geo=geo, geo_defs=defs, flags=old['flags'])
    return target, main, mod, build, key, pic


def capture(root, corpus, archive):
    t = r.clock()
    w = root/'base'
    w.mkdir(parents=True, exist_ok=True)
    target = dict(r.cases(corpus))['calgary-solid']
    src, data = r.rec.unpack(archive, w)

    def record(code):
        code = r.once(f.instrument(code), 'auto f=records[used++];',
                      'if(fnu<12){auto f=records[used++];')
        return r.once(code, 'flushRecords();\npost.learn(y);',
                      'flushRecords();}\npost.learn(y);')

    image, meta = r.rec.build(w, src, 0, data[183:], record, flags=['-O3'])
    exe = w/'teacher'
    exe.write_bytes(image)
    exe.chmod(0o700)
    with (w/'signals').open('wb') as log:
        out = subprocess.check_output(['./teacher'], cwd=w, env={}, stderr=log, timeout=5400)
    if out != target:
        raise ValueError('teacher replay mismatch')
    meta.update(signals=f.verify_signals(w), timing=r.elapsed(t))
    (w/'capture.json').write_text(json.dumps(meta))
    print(meta, flush=True)


def extend(mod, mask):
    if not mask:
        return mod
    def modify(code):
        code = r.once(mod(code), 'struct ExpertView: Expert {', f'''
#define FUSION {mask}
#include "fusion.h"
struct ExpertView: Expert {{
    Fusion fusion{{}};
    void learn(unsigned label) {{
        fusion.learn(label);
        Expert::learn(label);
    }}''')
        code = r.once(code, 'return Expert::forecast(f);',
                      'return fusion.forecast(Expert::forecast(f),fnu);')
        code = r.once(code, 'y=0;\nif(x<=mid)',
                      'if(post.fusion.implied>=0)y=post.fusion.implied;else{\ny=0;\nif(x<=mid)')
        return r.once(code, 'q=mid+1;\npost.learn(y);', 'q=mid+1;}\npost.learn(y);')
    return modify


def recode(w, key, mask):
    start = r.clock()
    defs = [f'-D{k}={v}' for k, v in zip(f.EXPERT_MACROS, key)]
    r.s.backend().tool(w, 'g++', '-O3', '-ffp-contract=off', *defs,
                       f'-DFUSION={mask}', HERE/'fusion_codec.cpp', '-o', 'encode')
    path = w/'predictions' if mask else f.signals_path(w)
    with path.open('rb') as inp:
        subprocess.run(['./encode'], cwd=w, stdin=inp, check=True)
    return (w/'trial.bin').read_bytes(), r.elapsed(start)


def spatial(root, corpus):
    w = root/'page'
    w.mkdir(exist_ok=True, parents=True)
    patch = f.selected(f.receipt(4))['key']
    options = f.patch_view(patch)+['FUSION_SPATIAL 1']
    page, meta = d.stream(w, (corpus/'pic').read_bytes(), 'multi', options)
    (w/'pic').write_bytes(page)
    (w/'page.json').write_text(json.dumps(meta))
    print(meta, flush=True)


# Explicit ablations. The fixed bootstrap is repriced even for identical streams.
GRID = [(0, 0), (0, 1), (1, 0), (18, 0), (20, 0),
        (22, 0), (30, 0), (31, 0), (31, 1)]


def search(root, corpus, archive, incumbent):
    t = r.clock()
    w = root/'trial'
    capture_meta = json.loads((root/'base/capture.json').read_text())
    if f.verify_signals(w) != capture_meta['signals']:
        raise ValueError('invalid trace')
    page_meta = json.loads((root/'page/page.json').read_text())
    page = (root/'page/pic').read_bytes()
    if r.digest(page) != page_meta['sha256']:
        raise ValueError('invalid page')
    target, main, mod, build, key, old_page = setup(w, corpus, archive, incumbent)
    prefix = f.selected(f.receipt(8))['key']
    rows, streams, costs = [], {}, {}
    for mask, spatial_mode in GRID:
        if mask not in streams:
            streams[mask], costs[str(mask)] = recode(w, key, mask)
        stream = streams[mask]
        if not mask and stream != main:
            raise ValueError('control failed to reproduce arithmetic stream')
        image, meta = build(stream, extend(mod, mask), page if spatial_mode else old_page,
                            spatial_mode)
        elf, row = f.close(w, image, meta, **f.configure_prefix(w, prefix))
        if not rows and elf != incumbent.read_bytes():
            raise ValueError('control ELF drift')
        row.update(mask=mask, spatial=spatial_mode, decisions=f.N-4948*(mask & 1),
                   main_sha256=r.digest(stream))
        (w/f'elf{len(rows)}').write_bytes(elf)
        rows.append(row)
        print(mask, spatial_mode, row['main'], row['pic'], row['total'], flush=True)
    result = dict(rows=rows, capture=capture_meta, spatial=page_meta, recodes=costs,
                  index=min(range(len(rows)), key=lambda i: rows[i]['total']),
                  predictions=r.digest((w/'predictions').read_bytes()), search=r.elapsed(t))
    (root/'search.json').write_text(json.dumps(result))
    return result


def verify(root, corpus, result, index):
    # Run only images produced by this invocation. No user-supplied executable.
    row = result['rows'][index]
    blob = (root/'trial'/f'elf{index}').read_bytes()
    if r.digest(blob) != row['sha256']:
        raise ValueError('ELF digest')
    target = dict(r.cases(corpus))['calgary-solid']
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp)/'recover'
        r.s.write(exe, blob)
        t = r.clock()
        out = subprocess.check_output(['./recover'], cwd=temp, env={}, timeout=7200)
        cost = r.elapsed(t)
    if out != target:
        raise ValueError('Calgary replay')
    return dict(index=index, timing=cost, output=r.digest(out), size=len(out))


def certificate(report):
    old = f.receipt(10)['winner']
    rows = report['rows']
    if [(a['mask'], a['spatial']) for a in rows] != GRID:
        raise ValueError('incomplete menu')
    if rows[0]['sha256'] != old['sha256'] or rows[0]['total'] != old['total']:
        raise ValueError('wrong incumbent')
    i = min(range(len(rows)), key=lambda j: rows[j]['total'])
    if i != report['index'] or report['capture']['signals'] != f.SIGNALS:
        raise ValueError('winner or capture')
    if {a['index'] for a in report['checks']} != {i, len(rows)-1}:
        raise ValueError('missing replay')
    for a in report['checks']:
        if a['output'] != old['output_sha256'] or a['size'] != old['output_bytes']:
            raise ValueError('Calgary digest')
    terms = []
    for row in rows:
        price = row['price']
        if row['pic'] != (report['spatial']['size'] if row['spatial'] else 18275):
            raise ValueError('wrong page size')
        if row['geo'] != 37783:
            raise ValueError('wrong geo size')
        values = [row[k] for k in ('mask', 'spatial', 'decisions', 'main', 'geo', 'pic')]
        values.extend([price['compressed'], price['bootstrap'], row['total']])
        if any(type(x) is not int or x < 0 for x in values):
            raise ValueError('invalid price')
        terms.append('⟨' + ','.join(map(str, values)) + '⟩')
    return (HERE/'Fusion.lean').read_text()+f"""
open Fusion
def measured : List Cost := [{','.join(terms)}]
theorem checked : certified measured {rows[i]['total']} = true := by decide
example : (∃ c ∈ measured, c.total = {rows[i]['total']}) ∧
    ∀ c ∈ measured, {rows[i]['total']} ≤ c.total := minimum checked
"""


def prove(report):
    t = r.clock()
    subprocess.run(['lean', '-DwarningAsError=true', '--stdin'], input=certificate(report),
                   text=True, check=True)
    return r.elapsed(t)


def finish(root, corpus, report):
    report['checks'] = []
    for index in dict.fromkeys([report['index'], len(GRID)-1]):
        check = verify(root, corpus, report, index)
        print(check, flush=True)
        report['checks'].append(check)
        (root/'checked.json').write_text(json.dumps(report))
    finalize(root, report)


def finalize(root, report):
    report['proof'] = prove(report)
    parts = [report['capture']['timing'], report['spatial']['timing'],
             report['search'], report['proof']] + [v['timing'] for v in report['checks']]
    report['cpu_s'] = round(sum(p['cpu_s'] for p in parts), 6)
    (root/'fusion.json').write_text(json.dumps(report, indent=2)+'\n')
    print('CPU seconds', report['cpu_s'], flush=True)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', nargs=4, type=Path,
                        metavar=('NEW_WORKDIR', 'CALGARY', 'CC580_ZIP', 'ROUND10_ELF'))
    args = parser.parse_args()
    if args.run is None:
        print(prove(json.loads((HERE/'fusion.json').read_text())))
        return
    root, corpus, archive, incumbent = [p.resolve() for p in args.run]
    root.mkdir()
    capture(root, corpus, archive)
    spatial(root, corpus)
    finish(root, corpus, search(root, corpus, archive, incumbent))


if __name__ == '__main__':
    main()
