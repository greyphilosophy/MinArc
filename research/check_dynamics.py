"""Check byte accounting and benchmarks without accepting unmeasured forecasts."""
from hashlib import sha256
from pathlib import Path
import json
from research.dynamics import Program

ROOT=Path(__file__).resolve().parents[1]
SIZES=[111261,768771,610856,102400,377109,21504,246814,53161,82199,513216,39611,71646,49379,93695]

def files(raw):
    manifest=(ROOT/'research/calgary.sha256').read_text().splitlines()
    assert len(raw)==sum(SIZES) and len(manifest)==len(SIZES)==14
    result={}
    offset=0
    for item,n in zip(manifest,SIZES):
        digest,name=item.split()
        data=raw[offset:offset+n]
        assert sha256(data).hexdigest()==digest,name
        result[name]=digest
        offset+=n
    return result

def validate(r):
    baseline=json.loads((ROOT/'evidence/weight-geometry.json').read_text())['corpora']
    assert set(r['corpora'])=={'Calgary','Canterbury'}
    for name,d in r['corpora'].items():
        old=baseline[name]
        assert d['trace']==old['trace_sha256']
        assert d['raw']==old['raw_sha256']==d['decode']['output_sha256']
        assert d['decode']['output_bytes']==old['input_bytes']
        assert d['size']==d['decode']['input_bytes']
        assert d['fixed']==old['overhead']['fixed']
        rows=d['rows']
        assert len(rows)==5 and len(d['replayed'])==5
        for row,packet in zip(rows,d['replayed']):
            desc=bytes.fromhex(row['program'])
            Program.load(desc)
            assert packet==len(desc)+row['payload']
            assert row['total']==packet+d['fixed']
        assert d['size']==min(row['total'] for row in rows)<old['bytes']
        grid=d['grid']
        assert len(grid)==32 and len(rows)*2<=len(grid)
        assert {(k,r) for k,r,n,t in grid}=={(k,r) for k in range(8) for r in (8,32,64,128)}
        assert d['search_cpu']<=grid[-1][-1]
        assert d['size']<min(n for k,r,n,t in grid)+d['fixed']
    assert len(r['linked'])==4
    assert len(r['side']['prices'])==8
    assert r['side']['prior']==r['linked'][0]['side']
    assert r['side']['events']==248986
    assert r['x86_cache']['candidate']==r['linked'][0]['sha']
    assert r['x86_cache']['sha']==baseline['Calgary']['raw_sha256']
    assert r['corpora']['Calgary']['files']=={n:h for h,n in
        (line.split() for line in (ROOT/'research/calgary.sha256').read_text().splitlines())}
    for i in (0,1):
        assert r['linked'][i+2]['side']==min(r['side']['prices'].values())
        assert r['linked'][i+2]['main']==r['linked'][i]['main']
    for p in r['linked']:
        assert p['total']==sum(p[k] for k in ['loader','packed','main','side','geo','pic'])
    assert r['x86']==min(p['total'] for p in r['linked'])
    assert r['screen'][0][-1]==r['linked'][0]['main']
    assert r['linked'][1]['main']==min(v[-1] for v in r['screen'][1:])
    assert all(a+b==n for a,b,n in r['screen'])
    return {**{k:v['size'] for k,v in r['corpora'].items()},'x86':r['x86']}

if __name__=='__main__':
    if not __debug__: raise SystemExit('enable assertions')
    print(validate(json.loads((ROOT/'evidence/learning-dynamics.json').read_text())))
