"""Price the complete family in Lean and independently recheck the residual spectrum."""
from pathlib import Path
from random import Random
import os,struct,subprocess as sp,tempfile
from ..model import SEED,fwht
from ..tensor import sign
from ..search import HERE,clock,elapsed,write,require,sha
from ..certify import ROOT
from .plan import HERE as STREAM
from .choose import read,audit


def frequencies():
    return [f for f in range(1,256) if f.bit_count()==4 and f!=15]


def direct(out):
    with (out/'signals').open('rb') as f:
        table=sp.check_output([out/'residual'],stdin=f)
    cols=list(struct.iter_unpack('<256q',table))
    require(len(cols)==32,'residual')
    fast=[fwht(c) for c in cols]
    energies=[]
    for mask in frequencies():
        signs=[sign(x,mask) for x in range(256)]
        v=[sum(x*a for x,a in zip(c,signs,strict=True)) for c in cols]
        require(v==[row[mask] for row in fast],'direct product')
        energies.append(sum(x*x for x in v))
    return dict(energies=energies,table=sha(table))


def witness(meta,weights):
    best=audit(meta)
    freq=frequencies()
    ws=weights['energies'].copy()
    require(len(ws)==len(freq) and all(w>=0 for w in ws),'spectrum')
    rng=Random(SEED)
    lines=['''import Arithmetic
namespace MinArc.Dequant.Arithmetic.Run
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000
''']
    require(len(meta['spectrum'])==3,'draw count')
    for i,r in enumerate(meta['spectrum']):
        ticket=rng.randrange(sum(ws)) if i else None
        require(r['ticket']==ticket and r['norm2']==sum(ws),'ticket')
        k=freq.index(r['mask'])
        require(r['energy']==ws[k],'energy')
        extra=(f'{ticket} < ws{i}.sum ∧ SQ.select ws{i} {ticket} = some {k}' if i else
               f'ws{i}.all (fun m => decide (m ≤ {ws[k]})) = true')
        lines.append(f'''def ws{i} : List Nat := {ws}
def masks{i} : List Nat := {freq}
theorem selection{i} : ws{i}.sum = {sum(ws)} ∧
    ws{i}[{k}]? = some {ws[k]} ∧ masks{i}[{k}]? = some {freq[k]} ∧
    {extra} := by decide
#print axioms selection{i}''')
        del ws[k],freq[k]
    def quote(r):
        return f"⟨{r['id']},{r['main']},{r['packed']}⟩"
    lines.append('def rows : List Entry := [\n  '+',\n  '.join(map(quote,meta['rows']))+']')
    lines.append(f'''def winner : Entry := {quote(best)}
theorem checked : audit rows winner 140 = true := by decide
theorem price : bytes winner = {best['total']} := by decide
theorem minimum : winner ∈ rows ∧ (∀ r ∈ rows, bytes winner ≤ bytes r) ∧
    ∀ id < 140, ∃ r ∈ rows, r.id = id := complete checked

def index (model variant : Nat) := if variant < 6 then model*6+variant else 120+model
theorem acrossGrid (model variant : Nat) (hm : model < 20) (hv : variant < 7) :
    ∃ r ∈ rows, r.id = index model variant ∧ {best['total']} ≤ bytes r := by
  have lt : index model variant < 140 := by unfold index; split <;> omega
  obtain ⟨r, hr, eq⟩ := minimum.2.2 _ lt
  exact ⟨r,hr,eq,price ▸ minimum.2.1 r hr⟩

theorem improvement : bytes winner + {572849-best['total']} = 572849 := by decide
#print axioms price
#print axioms minimum
#print axioms acrossGrid
#print axioms improvement
end MinArc.Dequant.Arithmetic.Run
''')
    return '\n'.join(lines)


def prove(out,frozen=False):
    start=clock()
    out=out.resolve()
    meta=read(out/'search.json')
    weights=read(out/'weights.json') if frozen else direct(out)
    src=witness(meta,weights)
    if frozen:
        require((out/'Minimum.lean').read_text()==src,'witness mismatch')
    else:
        write(out/'weights.json',weights)
        (out/'Minimum.lean').write_text(src)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'proofs').mkdir()
        log=[]
        for folder,name in [(ROOT,'proofs/SFX'),(HERE,'Dequant'),(STREAM,'Arithmetic'),(out,'Minimum')]:
            args=['lean','-j2','-DwarningAsError=true']
            if name!='Minimum':
                args.extend(['-o',str(d/(name+'.olean'))])
            filename=name+'.lean'
            r=sp.run([*args,filename],cwd=folder,env=dict(os.environ,LEAN_PATH=str(d)),
                     stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
            print(r.stdout,flush=True)
            require(r.returncode==0 and 'sorryAx' not in r.stdout,'proof')
            log.append(dict(file=filename,sha=sha((folder/filename).read_bytes()),log=r.stdout))
        if frozen:
            require(read(out/'proof.json')['transcript']==log,'proof source')
        else:
            write(out/'proof.json',dict(transcript=log,time=elapsed(start)))
