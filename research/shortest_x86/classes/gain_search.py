"""Conditional gain ranks branches. Only admissible byte bounds can cut them."""
import json
import math
import struct
import subprocess as sp
import tempfile
from pathlib import Path

import branch_search as br
from transform_classes import HERE, digest, require
from dequant.search import clock, elapsed, target, replay, write

EVIDENCE = HERE/'gain_evidence'


def block(g, h, ridge):
    # Eliminate prefix mass. Invert the two parity directions with one
    # Woodbury update to their unconditioned inverse.
    a, u, v, d, e, f = (h[0]+ridge, h[1], h[2], h[4]+ridge, h[5], h[8]+ridge)
    det = d*f-e*e
    require(a > 0 and det > 0)
    def solve(x, y):
        return (f*x-e*y)/det, (d*y-e*x)/det
    x, y = solve(u, v)
    den = a-u*x-v*y
    require(den > 0)
    m, j, k = g
    p, q = solve(j, k)
    mass = m*m/a
    banks = p*j+q*k
    j, k = j-u*m/a, k-v*m/a
    p, q = solve(j, k)
    conditional = j*p+k*q+(x*j+y*k)**2/den
    return mass, banks, conditional-banks


def fit(data):
    require(len(data)==4*256*96)
    result=[]
    for key in range(4):
        for rate in range(2):
            gains=[0.,0.,0.]
            for row in struct.iter_unpack('<12d',data[key*24576:(key+1)*24576]):
                parts=block(row[:3],row[3:],(1024,256)[rate])
                for i,x in enumerate(parts):
                    gains[i]+=x/(2*math.log(2))
            result.append(gains)
    return result


def ranking(rows, gains, scale):
    priorities=[]
    for r in rows:
        mode,key,rate=r['plan']
        m,b,interaction=gains[2*key+rate]
        # Seven-bank graph uses a single global bank proxy, no extra credit.
        gross=[0.,m,b,m+b+interaction,b][mode]*scale
        for pic in range(2):
            for basis in range(2):
                extra=r['pictures'][pic][0]-rows[0]['pictures'][0][0]+br.PIC[pic]-br.PIC[0]-6*basis
                priorities.append(round(8*extra-gross,6))
    return priorities


def evaluate(rows, leaves, scores):
    report=br.search(rows,lambda i: leaves[i],scores)
    require(report['winner']==min(range(84),key=lambda i:(leaves[i][0],i)))
    return report


def recode(image, bias):
    require(0<=bias<256 and image[258]==185)
    source=iter(image[995:1080])
    digits=bytearray()
    for byte in source:
        rank=(byte>>1 or next(source))
        new=(rank+185-bias)%256
        if 1<=new<128:
            digits.append(new*2+(byte&1))
        else:
            digits.extend((byte&1,new))
    return digits


def aliases(tmp,image,expected):
    options=[recode(image,b) for b in range(256)]
    width=min(map(len,options))
    require(width==85 and options[185]==image[995:1080])
    sp.run(['gcc','-O2',HERE.parent/'handoff.c','-o','inspect'],cwd=tmp,check=True)
    results=[]
    for bias,digits in enumerate(options):
        if len(digits)!=width:
            continue
        blob=bytearray(image)
        blob[258]=bias
        blob[995:1080]=digits
        (tmp/'packed').write_bytes(blob)
        (tmp/'packed').chmod(0o700)
        inner=sp.check_output(['./inspect'],cwd=tmp,env={},stdin=sp.DEVNULL)
        require(digest(inner)==expected)
        results.append([bias,len(blob),digest(blob),digest(inner)])
    return results


def ledger(data):
    rows=br.inputs()
    baseline=json.loads((HERE/'branch_results.json').read_text())
    br.audit(baseline['pruned'],baseline['exhaustive'])
    leaves=baseline['exhaustive']['leaves']
    reports={}
    for name,n in [('pilot',262144),('full',18022496)]:
        gains=data[name]
        require(len(gains)==8 and all(len(v)==3 and all(map(math.isfinite,v)) for v in gains))
        scores=ranking(rows,gains,18022496/n)
        reports[name]=dict(scores=scores,search=evaluate(rows,leaves,scores))
    variants=data['variants']
    require([v[0] for v in variants]==list(range(185,192)))
    require(all(v[1]==571259 and v[3]==rows[10]['pictures'][0][2] for v in variants))
    require(variants[0][2]==br.WINNER)
    prices=leaves+[v[1:3] for v in variants[1:]]
    require(len(set(h for _,h in prices))==90)
    return dict(reports=reports,prices=prices,baseline=len(baseline['pruned']['built']))


def run(args):
    if args.audit:
        return audit(EVIDENCE)
    out=args.directory.resolve()
    out.mkdir()
    t=clock()
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        br.prepare(args.cache,args.calgary,tmp)
        raw,manifest=target(args.calgary)
        image=args.image.read_bytes()
        require(digest(image)==br.WINNER)
        sp.run(['g++','-std=c++17','-O3','-ffp-contract=off',HERE/'gain.cpp','-o','fit'],cwd=tmp,check=True)
        with (args.cache/'signals').open('rb') as f:
            full=sp.check_output(['./fit','pilot'],cwd=tmp,stdin=f)
        data=dict(full=fit(full),pilot=fit((tmp/'pilot').read_bytes()))
        data['variants']=aliases(tmp,image,br.inputs()[10]['pictures'][0][2])
        data['ledger']=ledger(data)
        (out/'winner.run').write_bytes(image)
        (out/'winner.run').chmod(0o700)
        write(out/'search.json',dict(bytes=len(image),winner=digest(image),manifest=manifest,target=digest(raw)))
    data['time']=elapsed(t)
    write(out/'gain.json',data)
    live(args.cache,args.calgary,out)
    prove(out)
    replay(out,args.calgary)
    return audit(out)


def live(folder, cal, out):
    """Reprice the original images and replay every leaf visited by each policy."""
    t=clock()
    folder=folder.resolve()
    data=json.loads((out/'gain.json').read_text())
    prices=data['ledger']['prices']
    rows=br.inputs()
    for i,row in enumerate(rows):
        for pic in range(2):
            raw=(folder/f"{row['id']}-{pic+2}.run").read_bytes()
            require(digest(raw)==row['pictures'][pic][1])
            for j,b in enumerate([raw,br.positional(raw)]):
                require([len(b),digest(b)]==prices[4*i+2*pic+j])
    cost={'physical':elapsed(t)}
    for mode in ['bound','pilot','full']:
        t=clock()
        setting=data['ledger']['reports'].get(mode)
        priority=setting['scores'] if setting else None
        with tempfile.TemporaryDirectory() as name:
            tmp=Path(name)
            br.prepare(folder,cal,tmp)
            best,report=br.pruned(folder,tmp,rows,priority)
            require(digest(best)==br.WINNER)
            require(report['built']==evaluate(rows,prices,priority)['built'])
        cost[mode]=dict(time=elapsed(t),replayed=report['replays'])
        print(mode,cost[mode],flush=True)
        write(out/'live.json',cost)


def witness(data):
    costs=[p for p,_ in data['ledger']['prices']]
    return f"""namespace Gain
def prices : List Nat := {costs}
theorem measured : prices.length = 90 ∧ prices[41]? = some 571259 ∧
    prices.all (fun p => decide (571259 ≤ p)) = true ∧
    (prices.filter (· == 571259)).length = {costs.count(571259)} := by decide
theorem minimum (p : Nat) (hp : p ∈ prices) : 571259 ≤ p := by
  exact of_decide_eq_true ((List.all_eq_true.mp measured.2.2.1) p hp)
#print axioms minimum
end Gain
"""


def prove(out):
    t=clock()
    (out/'Ledger.lean').write_text(witness(json.loads((out/'gain.json').read_text())))
    logs=[]
    for path in (HERE/'Gain.lean',out/'Ledger.lean'):
        log=sp.check_output(['lean','-j1','-DwarningAsError=true',path.name],cwd=path.parent,text=True)
        require('sorryAx' not in log)
        logs.append(dict(source=digest(path.read_bytes()),log=log))
    write(out/'proof.json',dict(logs=logs,time=elapsed(t)))


def audit(out):
    read=lambda key:json.loads((out/(key+'.json')).read_text())
    data=read('gain')
    require(data['ledger']==ledger(data))
    require((out/'Ledger.lean').read_text()==witness(data))
    for path,row in zip((HERE/'Gain.lean',out/'Ledger.lean'),read('proof')['logs'],strict=True):
        require(digest(path.read_bytes())==row['source'] and 'sorryAx' not in row['log'])
    native=read('verified')
    require(native['winner']==br.WINNER and native['bytes']==571259 and
            native['output']==br.ir.TARGET and native['files']==14 and native['raw_bytes']==3141622)
    live_data=read('live')
    for mode in ['bound','pilot','full']:
        cfg=data['ledger']['reports'].get(mode)
        policy=cfg['scores'] if cfg else None
        result=evaluate(br.inputs(),data['ledger']['prices'],policy)
        require(live_data[mode]['replayed']==[br.inputs()[v[0]//4]['id'] for v in result['built']])
    times=[data['time'],read('proof')['time'],live_data['physical']]
    if 'prior' in native:
        history=json.loads((HERE/'branch_results.json').read_text())['native']
        require(native['prior']==history and history['exact'] is True and history['exit']==0
                and history['size']==native['raw_bytes'] and history['image']==native['winner']
                and history['output']==native['output'])
        times.extend([native['identity_check'],native['interrupted']])
    else:
        times.append(native['with_comparison'])
    times.extend(live_data[k]['time'] for k in ('bound','pilot','full'))
    require(all(t['cpu']>0 and abs(t['cpu']-t['system']-t['user'])<1e-5 for t in times))
    return dict(minimum=571259,images=90,sha=br.WINNER,
                measured_cpu=round(sum(t['cpu'] for t in times),6))
