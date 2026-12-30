"""Collect observed image prices, bind them to the archives and emit the Lean table.

Usage: python3 research/collect_images.py LAB
This rewrites evidence/image-models.json and the generated suffix in ImageModels.lean.
"""
from pathlib import Path
import json
import sys
from check_images import (ROOT, EVIDENCE, LEAN, MARK, STANDARD, check, read,
                          prices, layout, portfolios, totals, certificate)


def collect(lab, name, ref):
    old, new = lab/'base'/name, lab/'trial'/name
    r = read(new/'result.json')
    assert name == r['source']
    if name in STANDARD:
        b = ref['corpora'][name]
        member = dict(b['control']['encode']['member_offers'][0], joint=b['challenger']['bytes']-88)
        r.update(parent_members=member, parent_encode_cpu=round(b['staged_encode_cpu'],6),
                 parent_decode_cpu=b['challenger']['decode']['cpu'],
                 parent_encode_peak_kib=max(b['control']['encode']['peak_process_KiB'],
                                            b['challenger']['encode']['peak_kib']),
                 parent_decode_peak_kib=b['challenger']['decode']['peak_kib'])
    else:
        enc, dec = read(old/'compress.json'), read(old/'decompress.json')
        assert r['parent'] == enc['output_sha256'] and r['sha256'] == dec['output_sha256']
        if r['n'] < 4096:
            # The parent didn't display its ledger below the online threshold.
            assert r['old'] < 89+r['n']
            member = dict(packet=r['old']-88, literal=r['n']+1)
        else:
            member = enc['member_offers'][0]
        r.update(parent_members=member, parent_encode_cpu=enc['cpu_s'],
                 parent_decode_cpu=dec['cpu_s'], parent_encode_wall=enc['wall_s'],
                 parent_decode_wall=dec['wall_s'], parent_encode_peak_kib=enc['peak_process_KiB'],
                 parent_decode_peak_kib=dec['peak_process_KiB'])
    raw = (new/'out').read_bytes()
    r.update(parent_layout=layout((old/'wire').read_bytes(),raw),
             archive_layout=layout((new/'wire').read_bytes(),raw),
             whole=[], patches=[], declined=False, patched_member=None)
    log = (lab/(name+'.trial.log')).read_text()
    assert 'Skipping' not in log
    for line in log.splitlines():
        t = line.split()
        if line == 'image declined':
            r['declined'] = True
        elif t[0] in ('patch','image'):
            r['patches' if t[0]=='patch' else 'whole'].append(list(map(int,t[1:])))
        elif t[0] == 'patched':
            r['patched_member'] = int(t[1])
        elif t[0] == 'image_verify_s':
            r['inverse_cpu'] = float(t[1])
    assert 'inverse_cpu' in r and (r['declined'] or r['patches'] or r['whole'])
    prices(r)
    return r


def main(lab):
    ref = read(ROOT/'evidence/arithmetic-fit.json')
    names = [*STANDARD]+sorted(f.name for f in (lab/'sources').iterdir())
    rows = [collect(lab,name,ref) for name in names]
    c = {key:(ROOT/key).stat().st_size for key in ref['components']}
    online = c['core/joint_read']+c['bank_codec.py']+c['minarc.py']
    data = dict(base='25254e510192a2562d74224b60ddfdd1a876f583',
                parent={k:ref[k] for k in ('components','online_reader','default_reader','default_install')},
                current=dict(components=c,online_reader=online,default_reader=online+c['core/restore'],
                             default_install=sum(c.values())),rows=rows,
                totals={key:totals(group) for key,group in portfolios(rows).items()})
    data['auxiliary'] = {k:read(lab/(k+'.json')) for k in
                         ('build-joint','build-joint_read','image_tests4','regression','fresh',
                          'fixtures','proofchecked')
                         if (lab/(k+'.json')).exists()}
    for enc in sorted(lab.glob('fresh-*.enc')):
        name = enc.stem[6:]
        row = next(r for r in rows if r['source'] == name)
        e, d = read(enc), read(enc.with_suffix('.dec'))
        assert e['output_sha256'] == row['archive'] and d['output_sha256'] == row['sha256']
        assert enc.with_suffix('.mna').read_bytes() == (lab/'trial'/name/'wire').read_bytes()
        assert enc.with_suffix('.out').read_bytes() == (lab/'sources'/name).read_bytes()
        data['auxiliary']['fresh_'+name] = dict(encode=e, decode=d)
    for name in STANDARD:
        extra = lab/'new'/name/'result.json'
        if extra.exists():
            old = read(extra)
            assert old['old'] == old['new'] and old['exact'] and old['archive'] == ref['corpora'][name]['selected_sha256']
            data['auxiliary']['prior_replay_'+name] = old
    LEAN.write_text(LEAN.read_text().split(MARK)[0].rstrip()+'\n\n'+certificate(data))
    check(data, lab)
    EVIDENCE.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data['totals'],indent=2))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    main(Path(sys.argv[1]).resolve())
