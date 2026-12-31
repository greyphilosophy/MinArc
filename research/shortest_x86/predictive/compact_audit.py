"""Verify bounded four-region charges without requiring the private checkpoint."""
from .audit import HERE, check, read
from .compact import menu, trimmed

MODES = ('plain','trim','control')


def certificate(groups):
    def prices(mode):
        return ', '.join(str(r['packed']) for r in groups[mode]['rows'])
    return f"""import Init

namespace FourRegion

def charged (n : Nat) (xs : List Nat) := xs.map fun x => 61369 + n + x
def plain := charged 493728 [{prices('plain')}]
def trimmed := charged 493728 [{prices('trim')}]
def control := charged 493761 [{prices('control')}]

def minimum (v : Nat) (xs : List Nat) := v ∈ xs ∧ ∀ x ∈ xs, v ≤ x

theorem prices : minimum 569539 plain ∧ minimum 569167 (plain ++ trimmed) ∧
    minimum 569148 control ∧ minimum 569148 (plain ++ trimmed ++ control) := by
  unfold minimum
  decide

theorem target : plain.head? = some 569603 ∧ 569167 + 436 = 569603 ∧
    569167 + 25 ≤ 569603 ∧ 569148 + 19 = 569167 := by decide

end FourRegion
"""


def archived():
    return {k:read(HERE/f'compact-{k}.json') for k in MODES}


def validate(groups):
    control = list(trimmed())[:4]
    plans = dict(plain=list(menu()), trim=list(trimmed()), control=control)
    for mode,expected in plans.items():
        group = groups[mode]
        rows = group['rows']
        check(len(rows)==len(expected))
        for i,(row,plan) in enumerate(zip(rows,expected)):
            variant,columns,flag = plan
            check(row['id']==i and row['columns'] is columns and row['flag']==flag)
            check(row['variant']==(list(variant) if isinstance(variant,tuple) else variant))
            check(row['total']==61369+(493761 if mode=='control' else 493728)+row['packed'])
        check(group['best']==min(rows,key=lambda r:r['total']))
    pin = next(z for z in read(HERE/'results.json')['rows'] if z['key']=='full4-columns')
    check(groups['plain']['rows'][0]['sha']==pin['sha'])
    check(groups['plain']['payload']==groups['trim']['payload'])
    check((HERE/'CompactPrices.lean').read_text()==certificate(groups))
    return {k:g['best']['total'] for k,g in groups.items()}


def native(mode, folder, corpus):
    from ..champions.native import verify_pinned
    groups = archived()
    validate(groups)
    best = groups[mode]['best']
    path = folder/'native.json'
    verify_pinned(folder/'best.run',corpus,path,best['total'],best['sha'])
    return read(path)
