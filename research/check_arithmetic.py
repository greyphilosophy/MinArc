"""Audit independent bounds, control identity, actual packet prices and CLI replay."""
from fractions import Fraction
import json
from pathlib import Path
import sys
import time

import minarc as m
from research.bench_joint import measured
from research.check_joint import check


def audit(name, controls, d):
    folder = d/(name+'-final')
    t = time.process_time()
    row = check(d/name, controls/(name+'-old'),folder)
    trial = row['challenger']
    prior = json.loads((m.ROOT/'evidence/general-weights.json').read_text())['corpora'][name]
    assert prior['control']['encode']['output_sha256'] == row['control']['encode']['output_sha256']
    assert trial['raw_sha256'] == prior['challenger']['raw_sha256']
    assert trial['archive_sha256'] == row['selected_sha256']
    assert row['streams'][:-1] == prior['streams'][:-1]
    assert row['overhead'] == prior['overhead']
    assert trial['bytes'] <= trial['prior_regional_bytes'] <= prior['challenger']['bytes']
    metrics = measured([d/'check',d/(name+'.events'),folder/'model.log'],folder/'verification')
    metrics.pop('peak_kib')  # RUSAGE_CHILDREN can include a previous verification.
    row['bound_check'] = dict(metrics, result=(folder/'verification').read_text().strip())
    bounds = {}
    for line in (folder/'bounds.txt').read_text().splitlines():
        rate,j,n,lo,mid,hi,gl,gu,g,h,cut = map(int,line.split()[1:])
        bank = bounds.setdefault(rate,dict(cells=0,bits=0,pruned=0,wide=0,gap=Fraction(0)))
        assert j == bank['cells'] and gl+n == gu and cut == int(g*g <= 4*h)
        bank['gap'] += Fraction(2*max(0,gu*(mid-lo),-gl*(hi-mid)),(1<<24)*lo)
        bank['pruned'] += cut
        bank['cells'] += 1
        bank['bits'] += n
        bank['wide'] += (hi+8191)//8192-lo//8192 > 1
    assert len(bounds) == 2
    for b in bounds.values():
        assert b['cells'] == 256 and b['bits']*4 == (d/(name+'.events')).stat().st_size
        gap = b.pop('gap') * 10**9
        b['gap_upper_nanobits'] = -(-gap.numerator//gap.denominator)
    row['bounds'] = bounds
    row['bound_sha256'] = m.digest(folder/'bounds.txt')
    row['trace_sha256'] = m.digest(d/(name+'.events'))
    row['prior'] = dict(bytes=prior['challenger']['bytes'], staged_cpu=prior['staged_encode_cpu'],
                        decode_cpu=prior['challenger']['decode']['cpu'])
    row['audit_parent_cpu_including_replay'] = time.process_time()-t
    return row


def certificate(name,row):
    costs, new, programs, groups = [], [], [], []
    for line in row['challenger']['ledger']:
        f=line.split()
        if f[0]=='group':
            costs=[int(f[2])]
            groups.append(costs)
        elif f[0]=='price' and f[2]!='16':
            costs.append(int(f[3]))
        elif f[0]=='program':
            programs.append(len(f)-3)
        elif f[0]=='fitted':
            new.append((int(f[3]),int(f[4])))
    fixed = row['overhead']+sum(row['streams'][:-1])
    old = row['control']['encode']['member_offers'][0]
    outer = [88+x for x in old.values()]
    assert len(new)==5 and len(programs)==2
    assert fixed+min(costs) == row['challenger']['prior_regional_bytes']
    assert row['streams'][-1] == min(costs+[a+b for a,b in new])
    assert [min(xs) for xs in groups[:-1]] == row['streams'][:-1]
    # Include literal offers and every priced nonordinary alternative.
    fixed_expr = str(row['overhead']) + ''.join(
        f' + best {xs[0]} {xs[1:]}' for xs in groups[:-1])
    # A single group length includes the descriptor of each program.
    expr = ', '.join(f'{a}+{b}' for a,b in new)
    return f"""
def {name}Fixed := {fixed_expr}
def {name}Old : List Nat := {costs}
def {name}Fit : List Nat := [{expr}]
theorem {name}_minimum :
    best (best {outer[0]} {outer[1:]})
      (({name}Old ++ {name}Fit).map (fun n => {name}Fixed+n)) =
      {row['challenger']['bytes']} := by decide
"""


if __name__=='__main__':
    controls,d = map(Path,sys.argv[1:])
    rows = {n:audit(n,controls,d) for n in ('Calgary','Canterbury')}
    files = json.loads((m.ROOT/'evidence/general-weights.json').read_text())['new_install']['components']
    files = {p:(m.ROOT/p).stat().st_size for p in files}
    reader = sum(files[p] for p in ('core/joint_read','minarc.py','bank_codec.py'))
    report = dict(base='a01d62f7065a35212bbdfbc69d515502d241cc3b',components=files,
                  online_reader=reader,default_reader=reader+files['core/restore'],
                  default_install=sum(files.values()),corpora=rows)
    (d/'measured.lean').write_text(''.join(certificate(n,row) for n,row in rows.items()))
    print(json.dumps(report,indent=2))
