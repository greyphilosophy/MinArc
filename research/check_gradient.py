"""Check mode 17 prices against the previous certificate and the actual bytes."""
from pathlib import Path
import json
import sys
import time

import minarc as m
from research.bench_joint import measured
from research.check_joint import check


def certificate(name,row,prior):
    trial=row['challenger']
    before=prior['challenger']
    assert row['control']['encode']['member_offers']==prior['control']['encode']['member_offers']
    assert row['overhead']==prior['overhead'] and row['streams'][:-1]==prior['streams'][:-1]
    assert before['bytes']==trial['prior_bytes']
    assert row['selected_sha256']==trial['archive_sha256']
    assert trial['trace_sha256']==prior['trace_sha256']
    assert trial['raw_sha256']==before['raw_sha256']
    lines=trial['ledger'][:-1]
    keep=[s for s in lines if not s.startswith(('jacobian ','learned ','price 0 17 ','cpu_s '))]
    assert keep==[s for s in before['ledger'][:-1] if not s.startswith('cpu_s ')]
    offers=[list(map(int,s.split()[1:])) for s in lines if s.startswith('learned ')]
    assert [v[0] for v in offers]==list(range(5))
    assert all(len(v)==8 and all(0<=x<256 for x in v[1:7]) for v in offers)
    bodies=[v[-1] for v in offers]
    assert [x+6 for x in bodies]==[int(s.split()[3]) for s in lines if s.startswith('price 0 17 ')]
    fixed=row['overhead']+sum(row['streams'][:-1])
    assert trial['bytes']==min(before['bytes'],fixed+6+min(bodies))
    # Re-evaluate the incumbent offers using the same prices as PR 53.
    outer=[88+x for x in row['control']['encode']['member_offers'][0].values()]
    groups=[]
    for s in keep:
        x=s.split()
        if x[0]=='group': groups.append([int(x[2])])
        if x[0]=='price': groups[-1].append(int(x[3]))
    assert [min(xs) for xs in groups]==prior['streams']
    expression=str(row['overhead'])+''.join(f' + best {a[0]} {a[1:]}' for a in groups[:-1])
    return f"""
def {name}Fixed := {expression}
def {name}Prior := best (best {outer[0]} {outer[1:]})
    ({groups[-1]}.map (fun n => {name}Fixed + n))
theorem {name}_incumbent : {name}Prior = {before['bytes']} := by decide
theorem {name}_minimum :
    best {name}Prior ({bodies}.map (price {name}Fixed)) =
    {trial['bytes']} := by decide
"""


def audit(d,controls,name):
    t=time.process_time()
    folder=d/(name+'-final')
    row=check(d/name,controls/(name+'-old'),folder)
    model=(d/(name+'.model')).read_bytes()
    packet=(folder/'packet').read_bytes()
    assert packet[-len(model)+1:]==model[1:] and packet[-len(model)-8]==model[0]==17
    assert row['streams'][-1]==len(model)-1
    assert m.digest(d/(name+'.events'))==row['challenger']['trace_sha256']
    metrics=measured([d/'check',d/(name+'.events'),d/(name+'.log'),d/(name+'.model')],folder/'verified')
    metrics.pop('peak_kib')
    row['verify']=dict(metrics,result=(folder/'verified').read_text().strip())
    row['audit_parent_cpu_including_replay']=time.process_time()-t
    return row


if __name__=='__main__':
    d,controls=map(Path,sys.argv[1:])
    prev=json.loads((m.ROOT/'evidence/arithmetic-fit.json').read_text())
    rows={n:audit(d,controls,n) for n in prev['corpora']}
    (d/'measured.lean').write_text(''.join(certificate(n,r,prev['corpora'][n]) for n,r in rows.items()))
    components={p:(m.ROOT/p).stat().st_size for p in prev['components']}
    reader=sum(components[p] for p in ('core/joint_read','minarc.py','bank_codec.py'))
    print(json.dumps(dict(base='25254e510192a2562d74224b60ddfdd1a876f583',
        components=components,default_install=sum(components.values()),online_reader=reader,
        default_reader=reader+components['core/restore'],corpora=rows),indent=2))
