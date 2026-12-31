"""Cross-check the evidence and emit the Lean 4.19 certificate."""
from synth import *
from fit import generate
from palette import candidates

def load(file):
    return json.loads(P(file).read_text())

def assemble():
    rows=sum((load(D/(k+'.json'))['rows'] for k in ('control','learned','shared')),[])
    plans=[dict(name='base')]+generate()+list(candidates())
    require(len(rows)==len(plans)==11)
    require(load('check_gradient.json')['difference']<1e-6)
    for r,p in zip(rows,plans,strict=True):
        require(r['plan']==p)
        d=D/p['name']
        require(load(d/'row.json')==r)
        w=(d/'winner.run').read_bytes()
        x=(d/'inner').read_bytes()
        require(sha(w)==r['sha'] and len(w)==r['total']==r['packed']+r['loader']+r['main']+61758)
        require(sha(x)==r['inner'] and len(x)==r['front']+42581+r['main']+23977)
        require(sha(x[r['front']+42581:-23977])==r['stream'] and w.endswith(x[r['front']+4800:]))
        require(r['other']==61758 and r['loader']==1086 and r['handoff']['cpu_s']>0)
        s,b=model(p)
        require(s==(d/'expert.h').read_text() and b.replace('packet+539607;',f"packet+{42581+r['main']};")==(d/'decoder.cpp').read_text())
    require(rows[0]['sha']==load(A/'verified.json')['winner'])
    return rows

def render(rows):
    src=['import Precision','import Mixer','import Palette','set_option maxRecDepth 8192','set_option maxHeartbeats 4000000']
    rates={}
    for row in rows:
        p=row['plan']
        for k in ['row','col']:
            if k not in p:continue
            a=p[k]
            key=a['name']
            if key in rates:
                require(rates[key]==a)
                continue
            rates[key]=a
            items=[f'⟨{g},{q}⟩' for g,q in zip(a['G'],a['q'],strict=True)]
            src.append('def '+key+' : List Rates.RateRow := ['+','.join(items)+']')
            src.append(f"theorem best{key} : Rates.Optimal {a['h']} {key} := by apply Rates.checkedRates; native_decide")
        if 'palette' in p:
            a=p['palette']; key=p['name']
            src.append(f"def g{key} : List Int := {a['G']}")
            src.append(f"def q{key} : List Nat := {a['q']}")
            src.append(f"theorem best{key} : Palette.Optimal g{key} {a['h']} {a['a']} {a['b']} q{key} := by apply Palette.checked; native_decide")
            src.append(f"theorem cost{key} : Palette.cost g{key} {a['h']} q{key} = {a['cost']} := by native_decide")
    terms=[f"⟨{i},{r['main']},{r['packed']},{r['loader']}⟩" for i,r in enumerate(rows)]
    best=min(range(len(rows)),key=lambda i:rows[i]['total'])
    src.append('def ledger : List Precision.Row := ['+',\n'.join(terms)+']')
    src.append(f'def winner : Precision.Row := {terms[best]}')
    src.append('theorem smallest : Precision.Minimum ledger winner := by apply Precision.checked; decide')
    src.append(f"theorem bytesResult : winner.bytes = {rows[best]['total']} := by decide")
    src+=['#print axioms smallest','#print axioms Rates.solve_optimal','#print axioms Mixer.matrix_adjoint','#print axioms besttiematrix2']
    return '\n'.join(src)+'\n'
def proof():
    t=clock();rows=assemble()
    s=render(rows)
    P('Calgary.lean').write_text(s)
    log=''
    for name in ('Rates','Palette','Precision','Mixer','Calgary'):
        cmd=['lean','-j1','-DwarningAsError=true','-o',name+'.olean',name+'.lean']
        r=sp.run(cmd,env={**os.environ,'LEAN_PATH':str(ROOT)},text=True,stdout=sp.PIPE,stderr=sp.STDOUT)
        print(name,r.stdout,flush=True)
        r.check_returncode()
        log+=r.stdout
    require('sorryAx' not in log)
    result=dict(lean=run('lean','--version').decode(),certificate=sha(s.encode()),log=log,timing=elapsed(t))
    P('proof.json').write_text(json.dumps(result,indent=1))
if __name__=='__main__':proof()
