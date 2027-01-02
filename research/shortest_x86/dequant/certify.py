"""Check canonicalization, complete measurements, hashes and a kernel witness."""
from pathlib import Path
from itertools import product
import json
import os
import subprocess as sp
import tempfile

from .search import (BASE, HERE, INNER, LENGTH, TAIL, OTHER, MAIN, PIVOTS, RATES,
                     FRONT, clock, elapsed, sha, write, capture, target, candidates,
                     encode_masks, diagnostic, link)
from .model import normalize, require
from .tensor import canonical
from .spectral_certificate import confirm

ROOT = HERE.parents[2]
KEYS = list(product(range(3),range(14),range(3)))


def audit(data, base, raw, parts, inner, winner):
    require(data['control']==BASE==sha(base) and data['inner']==INNER==sha(inner),
            'control')
    require(data['target']==sha(raw) and data['manifest']==parts, 'input')
    require(data['main']==MAIN and data['other']==OTHER and
            sha(inner[LENGTH+37781:-23977])==
            '58cf8a6a3a1425f320efcc2fd3532ade50a423e5da1186d504b3db7906aea3bd',
            'fixed components')
    props = data['proposals']
    contracts = canonical(props)
    rows = data['rows']
    require([tuple(row['key']) for row in rows]==KEYS,'incomplete grid')
    require(len(contracts)==6, 'proposals')
    plans = 0
    for row in rows:
        h,f,r = row['key']
        pivot = PIVOTS[h]
        tag = [*pivot,inner[FRONT+25*pivot[0]+pivot[1]]] if pivot else None
        require(row['rate']==RATES[r] and row['pivot']==tag,'parameter')
        # All 32 masks and all arithmetic termination bytes remain charged.
        require(row['total']==row['loader']+row['packed']+TAIL and row['packed']>=4,
                'accounting')
        require(row['loader']==986+row['digits']+13*row['parity']+48*(h!=0),
                'unexpected instruction layout')
        require(len(bytes.fromhex(row['sha']))==32 and len(bytes.fromhex(row['stream']))==32,
                'missing digests')
        plans += contracts[(f-2)//2]['schedules'] if row['parity'] else 1
    idx = min(range(len(rows)), key=lambda i: rows[i]['total'])
    expect = idx if rows[idx]['total'] < len(base) else None
    require(data['selected']==expect and data['winner']==sha(winner) and
            len(winner)==data['bytes']==min(rows[idx]['total'],len(base)), 'selection')
    if expect is not None:
        require(rows[idx]['sha']==sha(winner), 'wrong image')
    else:
        require(winner==base,'control missing')
    return dict(tensors=contracts,schedules=plans,representatives=len(rows),
                collapsed=plans-len(rows),control=1)


def witness(data):
    prices = [(i,r['loader'],r['packed']) for i,r in enumerate(data['rows'])]
    prices.append((126,1094,12951))
    i = data['selected'] if data['selected'] is not None else 126
    q = lambda t: '⟨%d,%d,%d⟩'%t
    return '''import Dequant
namespace MinArc.Dequant.Calgary
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000
def rows : List Quote := [
  ''' + ',\n  '.join(map(q,prices)) + f''']
def winner : Quote := {q(prices[i])}
theorem checked : audit rows winner = true := by decide
theorem price : cost winner = {data["bytes"]} := by decide
theorem minimum : winner ∈ rows ∧ (∀ r ∈ rows, cost winner ≤ cost r) ∧
    ∀ id < 127, ∃ r ∈ rows, r.id = id := finiteMinimum checked

theorem acrossGrid (h f r : Nat) (a : h < 3) (b : f < 14) (c : r < 3) :
    ∃ q ∈ rows, q.id = index h f r ∧ {data["bytes"]} ≤ cost q := by
  obtain ⟨q, hq, eq⟩ := minimum.2.2 _ (Nat.lt_succ_of_lt (indexRange a b c))
  exact ⟨q,hq,eq,price ▸ minimum.2.1 q hq⟩

#print axioms minimum
#print axioms price
#print axioms acrossGrid
end MinArc.Dequant.Calgary
'''


def verify_receipt(work, control, corpus):
    t = clock()
    work = work.resolve()
    data = json.loads((work/'search.json').read_text())
    raw,parts = target(corpus)
    base = control.read_bytes()
    winner = (work/'winner.run').read_bytes()
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        inner, ms = capture(d,base)
        props,features = candidates(normalize(inner[:FRONT])+inner[FRONT:LENGTH],ms)
        require(props==data['proposals'],'spectrum')
        results = audit(data,base,raw,parts,inner,winner)
        for row in data['rows']:
            f = row['key'][1]
            require((row['mask'],row['parity'])==features[f], 'feature')
            ms[14] = row['mask']
            require(len(encode_masks(ms))==row['digits'], 'mask bytes')
        if data['selected'] is not None:
            r = data['rows'][data['selected']]
            ms[14] = r['mask']
            packed = winner[r['loader']:-TAIL]
            require(sha(packed)==r['stream'],'stream')
            args = encode_masks(ms),packed,inner[LENGTH:],r['rate'],r['parity'],r['pivot']
            require(link(d,*args)==winner and diagnostic(d,*args)==inner,'winner relink')
        src = witness(data)
        (work/'Calgary.lean').write_text(src)
        results.update(witness=sha(src.encode()), check=elapsed(t))
    write(work/'audit.json',results)
    write(work/'spectral.json',confirm(work,control))
    return results


def prove(work, *, check_only=False):
    start = clock()
    work = work.resolve()
    data = json.loads((work/'search.json').read_text())
    require(witness(data)==(work/'Calgary.lean').read_text(),'stale witness')
    frozen = json.loads((work/'spectral.json').read_text())
    require(sha((work/'Samples.lean').read_bytes())==frozen['source'],'stale samples')
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d/'proofs').mkdir()
        transcript = []
        # Reproduce the frozen transcript with the exact SFX module that
        # produced it. Fresh certificates still compile the live module.
        archived = (HERE/'evidence').resolve()
        source = archived if check_only and work == archived else ROOT
        for root,name,out in [(source,'proofs/SFX.lean','proofs/SFX.olean'),
                              (HERE,'Dequant.lean','Dequant.olean'),
                              (work,'Samples.lean',None),
                              (work,'Calgary.lean',None)]:
            args = ['lean','-j2','-DwarningAsError=true']
            if out:
                args += ['-o',str(d/out)]
            result = sp.run(args+[name],cwd=root,env=dict(os.environ, LEAN_PATH=str(d)),
                            stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
            print(result.stdout,flush=True)
            require(result.returncode==0 and 'sorryAx' not in result.stdout,'proof')
            transcript.append(dict(file=name, sha=sha((root/name).read_bytes()),log=result.stdout))
        if check_only:
            expected = json.loads((work/'proof.json').read_text())
            require(transcript == expected['transcript'], 'prefix proof source or transcript changed')
        else:
            write(work/'proof.json',dict(transcript=transcript, time=elapsed(start)))
