"""Recheck the recorded compact decoder minimum with Lean 4.19."""
import json
import os
from pathlib import Path
import sys
import tempfile
from .decoder import PROFILES, HERE, ROOT, sfx


def nat(x):
    if type(x) is not int or not 0 <= x < (1 << 48):
        raise ValueError('bad natural number')
    return x


def certificate(record):
    n = nat(record['size'])
    rows = record['rows']
    if [nat(r['mask']) for r in rows] != list(range(32)):
        raise ValueError('incomplete subset list')
    terms = []
    for r in rows:
        bits = [nat(x) for x in r['bits']]
        if len(bits) != 5:
            raise ValueError('incomplete grid list')
        g = min(range(5),key=lambda j:(bits[j]+39)//8)
        if nat(r['grid']) != g:
            raise ValueError('wrong grid')
        offers = r['offers']
        if [o['profile'] for o in offers] != list(PROFILES):
            raise ValueError('incomplete decoder list')
        fields = []
        for o in offers:
            fields.append(f"⟨{nat(o['reader'])},{nat(o['payload'])},{nat(o['total'])}⟩")
        idx = min(range(6), key=lambda j:offers[j]['total'])
        if (idx != nat(r['chosen']) or offers[idx]['total'] != nat(r['total']) or
                offers[idx]['sha256'] != r['sha256']):
            raise ValueError('profile selection')
        terms.append(f"⟨{bits[g]},{bits},[{','.join(fields)}]⟩")
    w = min(range(32), key=lambda m:rows[m]['total'])
    if nat(record['mask']) != w:
        raise ValueError('mask selection')
    j, best = rows[w]['chosen'], rows[w]['total']
    return f"""import Decoder
open Gln.Switch Gln.Decoder
set_option maxRecDepth 16384
set_option maxHeartbeats 16000000
structure Row where
  bits : Nat
  grids : List Nat
  offers : List Price

def rows : List Row := [{','.join(terms)}]
def row (m : Mask) := rows.getD m.val ⟨0,[],[]⟩
def offer (m : Mask) (p : Profile) := (row m).offers.getD p.val ⟨0,0,0⟩
theorem coverage : rows.length = 32 ∧ ∀ m : Mask, (row m).offers.length = 6 := by decide
theorem grids : ∀ m : Mask,
    (row m).grids.length = 5 ∧ (row m).bits ∈ (row m).grids ∧
    (row m).grids.all (fun b => ((row m).bits + 39)/8 ≤ (b + 39)/8) = true := by decide
theorem checked : ∀ m : Mask, ∀ p : Profile,
    valid {n} (row m).bits {best} p (offer m p) = true := by decide
theorem attained : (offer {w} {j}).image = {best} := by decide
theorem certified (s : Channel → Bool) :
    ∃ m ∈ masks, on m = s ∧ ∀ p : Profile,
      (offer {w} {j}).image ≤ (offer m p).image := by
  obtain ⟨m,h,e⟩ := complete s
  refine ⟨m,h,e,?_⟩
  intro p
  rw [attained]
  exact lowerBound _ _ _ _ _ (checked m p)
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
        for name in ['Gln', 'Contexts', 'Switch', 'Decoder']:
            sfx.tool(HERE, 'lean', '-o', w/(name+'.olean'), name+'.lean')
        print(sfx.tool(w, 'lean', '--stdin', data=source.encode()).decode())


if __name__ == '__main__':
    t = sfx.cpu()
    audit(json.loads(Path(sys.argv[1]).read_text()))
    print('Certificate CPU seconds', sfx.cpu()-t)
