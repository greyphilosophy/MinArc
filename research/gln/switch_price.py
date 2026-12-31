"""Recompute the measured 32 by 5 minimum in Lean, without executing an ELF."""
from pathlib import Path
import json
import os
import sys
import tempfile
from mixer import ROOT, sfx

HERE = ROOT/'research/gln'


def nat(x):
    if type(x) is not int or not 0 <= x < (1 << 48):
        raise ValueError('expected bounded natural number')
    return x


def certificate(record):
    n = nat(record['size'])
    rows = record['rows']
    if len(rows) != 32 or any(nat(r['mask']) != m for m,r in enumerate(rows)):
        raise ValueError('mask coverage')
    terms = []
    for r in rows:
        bits = [nat(g['bits']) for g in r['grids']]
        if [g['width'] for g in r['grids']] != [64,256,1024,4096,16384]:
            raise ValueError('grid coverage')
        selected = min(range(5), key=lambda j:(bits[j]+39)//8)
        if selected != nat(r['grid']) or nat(r['payload']) + nat(r['other']) != nat(r['total']):
            raise ValueError('inconsistent image price')
        terms.append(f"⟨{r['other']},{bits},{selected},{r['total']}⟩")
    w = min(range(32), key=lambda m: rows[m]['total'])
    if w != nat(record['mask']):
        raise ValueError('wrong winner')
    best = rows[w]['total']
    return f"""import Switch
open Gln.Switch
set_option maxRecDepth 8192
set_option maxHeartbeats 4000000
def row : Mask → Measured := fun m =>
  ([{','.join(terms)}] : List Measured).getD m.val ⟨0,[],0,0⟩
theorem checked : ∀ m : Mask, check {n} {best} (row m) = true := by decide
example : (row {w}).image = {best} := by decide
theorem certified (s : Channel → Bool) :
    ∃ m ∈ masks, on m = s ∧ ∀ b ∈ (row m).bits,
      (row {w}).image ≤ imageCost {n} (row m).reader b := by
  obtain ⟨m,h,e⟩ := complete s
  refine ⟨m,h,e,?_⟩
  intro b hb
  have win : (row {w}).image = {best} := by decide
  rw [win]
  exact lower _ _ _ (checked m) b hb
#print axioms certified
"""


def audit(record):
    source = certificate(record)
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp).resolve()
        os.environ['LEAN_PATH'] = str(w)
        (w/'proofs').mkdir()
        for name in ['proofs/Primitives', 'proofs/Mixer']:
            sfx.tool(ROOT, 'lean', '-o', w/(name+'.olean'), name+'.lean')
        for name in ['Gln', 'Contexts', 'Switch']:
            sfx.tool(HERE, 'lean', '-o', w/(name+'.olean'), name+'.lean')
        print(sfx.tool(w, 'lean', '--stdin', data=source.encode()).decode())


if __name__ == '__main__':
    t = sfx.cpu()
    audit(json.loads(Path(sys.argv[1]).read_text()))
    print('Certificate CPU seconds', sfx.cpu()-t)
