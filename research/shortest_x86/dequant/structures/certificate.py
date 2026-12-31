"""Bind the full grid, the two screening stages and the checked Lean instance."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
from ..model import encode_masks,parse_masks
from ..search import clock,elapsed,write,require,sha,OTHER,HERE as DQ
from ..stream.plan import N,LEVELS,SIGNALS
from .screen import HERE,P,read,train,plan_for,specialize,INCUMBENT,INNER
from .outer import singles,finalists,revise
from . import route,lines

ROOT=DQ.parents[2]
EVIDENCE=HERE/'evidence'
PHASES=('fit','loader','pilots','streams','builds','outer','cross','routed','handoffs',
        'lines','line_streams','line_handoffs')

def select(rows):
    """Charge the complete executable and keep the incumbent on a tie."""
    require(rows and rows[0]['id']==0 and rows[0]['total']==572716,'control first')
    return min(rows,key=lambda r:r['total'])

def audit(out):
    """No binary dependencies. Recompute all finite choices from the receipts."""
    (fit,load,pilot,streams,builds,outer,cross,routed,handoffs,
     line,checks,last)=[read(out/(k+'.json')) for k in PHASES]
    d=read(DQ/'stream/evidence/search.json')
    require(fit['target']==d['target'] and fit['manifest']==d['manifest'] and
            fit['control']==load['control']==INCUMBENT and load['inner']==INNER,'corpus binding')
    require(fit['levels']==LEVELS and fit['signals']==SIGNALS and fit['pilot']==P,'trace')
    counts=fit['hankel']['rows']
    require(len(counts)==64 and all(len(row)==8 and all(type(n) is int and n>=0 for n in row)
            for row in counts) and sum(map(sum,counts))==P-8 and train(counts)==fit['hankel'],'states')
    for pk,band in zip(fit['peaks'],([2,3],[4,6],[7,12]),strict=True):
        m=pk['mask']
        require(band==pk['band'] and 4096<=m<P and m%4096!=0
                and band[0]<=m.bit_count()<=band[1] and abs(pk['coefficient'])<=P*65535,'peak')
    def stream(row,plan,n):
        require(row['plan']==plan and row['decisions']==n and row['readback'] is True
                and row['model']==sha(specialize(fit,plan).encode())
                and row['main']>0 and len(bytes.fromhex(row['stream']))==32,'arithmetic readback')
    pilotPlans=[[0]*5]+[[k if i==j else 0 for i in range(5)] for j in range(5) for k in (1,2,3)]
    for r,plan in zip(pilot['rows'],pilotPlans,strict=True):
        stream(r,plan,P)
    picked=[min(pilot['rows'][1+3*i:4+3*i],key=lambda r:r['main'])['plan'][i] for i in range(5)]
    require(picked==pilot['selected'],'pilot choice')
    for i,r in zip(range(32),streams['rows'],strict=True):
        require(r['id']==i,'stream id')
        stream(r,plan_for(i,picked),N)
    require(streams['rows'][0]['stream']==d['rows'][d['selected']]['stream'],'reference stream')
    masks=outer['masks']
    require(len(encode_masks(masks))==100,'control masks')
    for pk,band in zip(outer['peaks'],([2,4],[5,7],[8,12]),strict=True):
        m=pk['mask']
        require(pk['band']==band and band[0]<=m.bit_count()<=band[1]
                and 256<=m<65536 and m%256 not in (0,66) and m//256!=66
                and pk['energy']>=0,'outer bands')
    singles_list=list(singles(masks,outer['peaks']))
    proposals=singles_list+finalists(outer['rows'][:len(singles_list)])
    for r,edits in zip(outer['rows'],proposals,strict=True):
        require(edits==r['edits'] and 32<=r['digits']==len(encode_masks(revise(masks,edits)))<=107 and
                len(bytes.fromhex(r['packet']))==32 and
                r['packed']>=4 and r['total']==977+r['digits']+r['packed']+558784,'outer quote')
    selected=min(outer['rows'],key=lambda r:r['total'])
    require(selected==outer['chosen'] and selected['total']==outer['winner']['total']
            and outer['winner']=={k:v for k,v in cross['rows'][0].items() if k not in ('id','stream')},
            'outer choice')
    rows=builds['rows']+cross['rows']+routed['rows']
    require(len(builds['rows'])==len(cross['rows'])==32 and len(routed['rows'])==64,'coverage')
    require(routed['edits']==route.projection(outer),'shared projection')
    lengths=[100,selected['digits'],len(route.DIGITS),
             len(encode_masks(revise(parse_masks(route.DIGITS),routed['edits'])))]
    require(handoffs['rows']==[{k:r[k] for k in ('id','sha','inner')} for r in rows],'handoffs')
    for i,r in enumerate(rows):
        s=streams['rows'][i%32]
        require(r['id']==i and 256<=r['front']<65536 and r['packed']>=4 and
                r['digits']==lengths[i//32] and
                r['total']==(977 if i<64 else 991)+r['digits']+r['packed']+OTHER+r['main'],'charge')
        require(r['stream']==s['stream'] and r['main']==s['main'] and
                r['outer_exact'] is True and r['inner']==rows[i%32]['inner'] and
                r['front']==rows[i%32]['front'],'recovery')
        require(all(len(bytes.fromhex(r[k]))==32 for k in ['inner','sha']),'digest')
    require(rows[0]['sha']==INCUMBENT and rows[0]['total']==572716 and rows[0]['inner']==INNER,
            'reference price')
    require(rows[64]['sha']==route.BASE and rows[64]['total']==572615,'shared control price')
    require(line['control']==lines.BASE and line['side']==lines.SIDE and
            len(line['rows'])==65,'line inputs')
    for i,(s,c) in enumerate(zip(streams['rows'],checks['rows'],strict=True)):
        require(c==dict(id=i,model=s['model'],stream=s['stream'],side=lines.SIDE,
                        decisions=N,readback=True),'suffix readback')
    for i,(r,h) in enumerate(zip(line['rows'],last['rows'],strict=True),128):
        s=streams['rows'][i%32]
        require(i==r['id'] and h=={k:r[k] for k in ('id','sha','inner')},'line handoff')
        require(256<=r['front']<65536 and r['packed']>=4 and
                r['digits']==(106 if 160<=i<192 else 104) and
                r['main']==s['main'] and r['stream']==s['stream'] and
                r['total']==(998 if i==192 else 991)+r['digits']+r['packed']+
                            37781+r['main']+5242+18275,'line charge')
        base=line['rows'][i%32]
        require(r['front']==base['front'] and r['inner']==base['inner'] and
                all(len(bytes.fromhex(r[k]))==32 for k in ['inner','sha']),'line image')
        if i<192:
            require(r['outer_exact'] is True,'line diagnostic')
    rows+=line['rows']
    require(rows[192]['sha']==lines.BASE and rows[192]['total']==572220 and
            rows[192]['inner']==lines.INNER,'line control')
    require(len({r['sha'] for r in rows})==193,'duplicate program')
    winner=select(rows)
    return rows,winner

def candidate(out,i):
    return out/('projections' if i==32 else f'b{i}')/'candidate.run'

def choose(out):
    start=clock()
    rows,best=audit(out)
    fit=read(out/'fit.json')
    outer=read(out/'outer.json')
    for i,r in enumerate(rows):
        b=candidate(out,i).read_bytes()
        require(sha(b)==r['sha'] and len(b)==r['total'],'physical executable')
        model=out/f's{i%32}'
        stream=(model/'main').read_bytes()
        task=out/(('b' if i<128 else 'l')+str(i%32))
        inner=(task/'inner').read_bytes()
        fixed=977 if i<64 else (998 if i==192 else 991)
        remaining=23977 if i<128 else 23517
        expected=specialize(fit,read(model/'receipt.json')['plan'])
        require((model/'expert.h').read_text()==(task/'expert.h').read_text()==expected,'same header')
        require(sha(inner)==r['inner'] and sha(stream)==r['stream']
                and stream==inner[r['front']+42581:-remaining] and
                b[fixed+r['digits']+r['packed']:]==inner[r['front']+4800:],'payload')
        if i>=128:
            require(sha(inner[-23517:-18275])==lines.SIDE,'line payload')
        masks=outer['masks'] if i<64 else parse_masks(route.DIGITS)
        if i//32 in (1,3,5):
            masks=revise(masks,outer['chosen']['edits'] if i<64 else route.projection(outer))
        require(b[fixed:fixed+r['digits']]==encode_masks(masks),'mask bytes')
        if i==32:
            offset=977+r['digits']
            require(sha(b[offset:offset+r['packed']])==outer['chosen']['packet'],'selected projection')
    image=candidate(out,best['id']).read_bytes()
    (out/'winner.run').write_bytes(image)
    (out/'winner.run').chmod(0o700)
    result=dict(winner=best['sha'],bytes=best['total'],selected=best['id'],
                target=fit['target'],manifest=fit['manifest'],time=elapsed(start))
    write(out/'search.json',result)
    return best

def hankel_witness(fit):
    h=fit['hankel']
    rows=h['rows']
    reps=[rows[i] for i in h['representatives']]
    return f"""import Structures
namespace MinArc.Structures.Fit
open Hankel
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000

def counts : List Row := {rows}
def centers : List Row := {reps}
def assignments : List Nat := {h['groups']}
theorem dimensions : counts.length = 64 ∧ centers.length = 8 ∧
    assignments.length = counts.length ∧ (counts.map List.sum).sum = 1048568 ∧
    counts.all (fun row => decide (row.length = 8)) = true := by decide
theorem nearestRows :
    (counts.zip assignments).all (fun p =>
      nearest (smooth p.1) (centers.map smooth) p.2) = true := by decide

theorem cluster (xs : Row) (k : Nat) (h : (xs,k) ∈ counts.zip assignments) :
    ∃ x, (centers.map smooth)[k]? = some x ∧
      ∀ y ∈ centers.map smooth, distance (smooth xs) x ≤ distance (smooth xs) y := by
  exact nearestSound ((List.all_eq_true.mp nearestRows) _ h)

#print axioms dimensions
#print axioms nearestRows
#print axioms cluster
end MinArc.Structures.Fit
"""

def witness(out):
    rows,w=audit(out)
    selection=read(out/'search.json')
    require((selection['selected'],selection['winner'],selection['bytes'])==
            (w['id'],w['sha'],w['total']),'selection')
    quote=lambda r:'⟨{id},{digits},{packed},{main},{total}⟩'.format(**r)
    initial=select(rows[:128])
    ledger=',\n  '.join(map(quote,rows))
    costs=[r['total'] for r in read(out/'outer.json')['rows']]
    return f"""import Structures
namespace MinArc.Structures.Cal
set_option maxRecDepth 8192
set_option maxHeartbeats 12000000

def prices : List Nat := {costs}
theorem projectionMinimum : {rows[32]['total']} ∈ prices ∧
    prices.all (fun n => decide ({rows[32]['total']} ≤ n)) = true := by decide

def rows : List Quote := [
  {ledger}]
def winner : Quote := {quote(w)}
theorem firstGrid : audit (rows.take 128) {quote(initial)} 128 = true := by decide
theorem measured : audit rows winner 193 = true := by decide
theorem minimum : winner ∈ rows ∧ (∀ r ∈ rows, r.actual = price r ∧
    winner.actual ≤ r.actual) ∧ ∀ i < 193, ∃ r ∈ rows, r.id = i := sound measured

theorem allFamilies (a b c d e : Bool) (wrapper : Nat) (hw : wrapper < 6) :
    ∃ r ∈ rows, r.id = slot a b c d e + wrapper*32 ∧
      {w['total']} ≤ r.actual := by
  have hi := slotRange a b c d e
  have lim : slot a b c d e + wrapper*32 < 193 := by omega
  obtain ⟨r,h,eq⟩ := minimum.2.2 _ lim
  exact ⟨r,h,eq,(minimum.2.1 r h).2⟩

theorem saving : winner.actual + {572716-w['total']} = 572716 ∧
    winner.actual + {572615-w['total']} = 572615 ∧
    winner.actual + {572220-w['total']} = 572220 := by decide
#print axioms projectionMinimum
#print axioms firstGrid
#print axioms minimum
#print axioms allFamilies
#print axioms saving
end MinArc.Structures.Cal
"""

def sources():
    """Bind the search and verification code. Never store a path to a local input."""
    files=[HERE/name for name in (
        'Structures.lean','models.h','bench.cpp','fit.cpp','packing.py','screen.py',
        'outer.py','route.py','handoff.py','lines.py','runner.py','certificate.py')]
    files += [DQ/name for name in (
        'loader.ld','prefix.S','masks.inc','host.c','model.py','search.py',
        'stream/build.py','stream/plan.py','stream/src/expert.h','stream/src/packet.S',
        'stream/src/image.ld','stream/src/learned.inc','stream/src/raster.h')]
    files += [DQ.parent/name for name in (
        'prefix.c','handoff.c','pasqda/recode.cpp','pasqda/validate.cpp','backoff.h',
        'composition.h','numeric.h','post.h','patch.h')]
    return {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in files}

def inputs(out):
    return {k:sha((out/(k+'.json')).read_bytes()) for k in (*PHASES,'search')}

def prove(out,frozen=False):
    start=clock()
    out=out.resolve()
    for filename,data in [('Fit.lean',hankel_witness(read(out/'fit.json'))),('Portfolio.lean',witness(out))]:
        if frozen:
            require((out/filename).read_text()==data,'stale '+filename)
        else:
            (out/filename).write_text(data)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        (d/'proofs').mkdir()
        results=[]
        for folder,name in [(ROOT,'proofs/SFX'),(DQ,'Dequant'),(DQ/'stream','Arithmetic'),
                            (HERE,'Structures'),(out,'Fit'),(out,'Portfolio')]:
            cmd=['lean','-j2','-DwarningAsError=true']
            if folder!=out:
                cmd+=['-o',str(d/(name+'.olean'))]
            file=name+'.lean'
            r=sp.run([*cmd,file],cwd=folder,env=dict(os.environ,LEAN_PATH=str(d)),
                     stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
            print(r.stdout,flush=True)
            require(r.returncode==0 and 'sorryAx' not in r.stdout,'Lean check '+file)
            results.append(dict(file=file,sha=sha((folder/file).read_bytes()),log=r.stdout))
    record=dict(transcript=results,sources=sources(),inputs=inputs(out))
    if frozen:
        saved=read(out/'proof.json')
        require(all(saved[k]==v for k,v in record.items()),'proof mismatch')
    else:
        write(out/'proof.json',dict(**record,time=elapsed(start)))
