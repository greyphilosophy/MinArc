"""Read the preserved Spark cache and emit aggregate diagnostics only."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from . import twelve as t
from ..split.audit import ORDER

PLANS = ('single_keep','global_router','local_router','file','history8',
         'history12','miss_history','adaptive','hindsight')
BINS = ('0-127','128-1023','1024-4095','4096-32767')
UNIT = 8 << 24
N = 18014432


def require(ok):
    if not ok:
        raise ValueError('inconsistent diagnostic receipt')


def summarize(raw, size=12):
    require(size in (4,12))
    pins = json.loads((t.o.HERE/'twelve.json').read_text())
    t.check_reference(pins)
    control, oracle = pins[0], pins[size-1]
    rows = dict(zip(PLANS,raw['plans'],strict=True))
    base = control['charge']
    require(rows['single_keep'][:2]==[control['main'],base])
    require(rows['hindsight'][:2]==[oracle['replay'],oracle['charge']])
    result = dict(forecasts=size, coded=N, plans={})
    fields = ('events','all_wrong','all_below_1_in_16','base_q24','best_q24','wrong_q24')
    for key, labels in [('files',ORDER[:12]),('spread',BINS)]:
        table = raw[key]
        require(all(0<=r[2]<=r[1]<=r[0] and 0<=r[5]<=r[4]<=r[3] for r in table))
        require(sum(r[0] for r in table)==N and sum(r[3] for r in table)==base)
        require(sum(r[4] for r in table)==oracle['charge'])
        result[key] = {name:dict(zip(fields,r,strict=True),opportunity_q24=r[3]-r[4])
                       for name,r in zip(labels,table,strict=True)}
    totals = [sum(x) for x in zip(*raw['files'])]
    require(totals==[sum(x) for x in zip(*raw['spread'])])
    result['totals'] = dict(zip(fields,totals))
    require(totals[5]==rows['hindsight'][5])
    for name,(main,q,out,gain,harm,wrong,extra) in rows.items():
        require(q+gain==base+harm and q<=main*UNIT and 0<=out<=N)
        if name in ('single_keep','global_router','local_router','hindsight'):
            require(out==extra==0 and q>=oracle['charge'])
        result['plans'][name] = dict(main=main, saved_bytes=control['main']-main,
            charge_q24=q,outside=out,gain_q24=gain,harm_q24=harm,
            shared_error_savings_q24=rows['single_keep'][5]-wrong,
            other_savings_q24=base-q-rows['single_keep'][5]+wrong,
            extra_hindsight_gain_q24=extra)
    expanded = raw['expanded_charge']
    gains = [x[-1] for x in rows.values()]
    require(max(gains)<=oracle['charge']-expanded<=sum(gains))
    result['expanded_charge_q24'] = expanded
    result['expanded_floor_bytes'] = (expanded+UNIT-1)//UNIT
    result['best_causal_probe'] = min(PLANS[:-1],key=lambda k:rows[k][0])
    return result


def replay(cache, source):
    if sys.byteorder!='little':
        raise ValueError('little endian required')
    hashes = t.validate(cache)
    expected = json.loads((t.o.HERE/'twelve.json').read_text())
    require(hashes=={r['name']:r['sha256'] for r in expected})
    paths = [cache/(n+'.forecast') for n in t.SIZES]
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        t.o.reader_inputs(w)
        subprocess.run(['g++','-std=c++17','-O3','-I',w,t.o.HERE/source,
                        '-o',w/'diag'],check=True)
        with paths[0].open('rb') as f:
            raw = json.loads(subprocess.check_output([w/'diag',*paths[1:]],cwd=w,stdin=f))
    return raw


def run(cache):
    return summarize(replay(cache, "diagnostics.cpp"))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    print(json.dumps(run(p.parse_args().cache.resolve()),indent=2))
