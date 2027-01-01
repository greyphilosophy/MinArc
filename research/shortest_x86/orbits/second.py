"""Only compute the orbit in the second arithmetic group."""
from . import search
from .model import HOOK, once
from .characters import render as control

MENU = {'isolated':'age', 'share_near':'3-age', 'share_far':'age-2'}


def render(name):
    if name == 'single':
        return control(name)
    src, trie = search.render(search.BASE)
    body = ('if(file>=10){' + search.orbit(2, 3) +
            'active=correction[' + MENU[name] + '];}else active=correction[0];')
    return once(src, HOOK, body), trie


def check(grid):
    from ..width_tiers.audit import check_grid
    from .filters import grid as prior
    rows = check_grid(grid, ('single', *MENU), render, {})
    old = prior()['single']
    if grid['single']['repack']['rows'] != old['repack']['rows']:
        raise ValueError('control changed')
    prefix = old['forecast']['rows'][0]['groups'][0]
    for cell in grid.values():
        if cell['forecast']['rows'][0]['groups'][0] != prefix:
            raise ValueError('first group changed')
    return rows


def certificate(rows):
    tags = dict(single='shared', isolated='isolated', share_near='near', share_far='far')
    data = ',\n  '.join(f"((.{tags[x['name']]},{str(x['columns']).lower()},{x['key']}),"
                       f"{x['main']},{x['packed']})" for x in rows)
    best = min(rows, key=lambda x:x['total'])
    return f"""import Second
namespace Second
def charges : List ((Policy × Bool × Nat) × Nat × Nat) := [
  {data}]
def totals := charges.map fun x => Orbits.price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {best['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end Second
"""


def audit():
    from .joint import read, HERE
    from ..suffix.audit import verify_native
    rows = check(read('second.json'))
    if (HERE/'SecondPrices.lean').read_text() != certificate(rows):
        raise ValueError('stale certificate')
    best = min(rows,key=lambda x:x['total'])
    verify_native(best,read('second-native.json'))
    return best


def rebuild(w, seed, cal, signals):
    from .joint import read
    from ..width_tiers.runner import rebuild as replay
    from ..tempering.build import r
    best = audit()
    report = replay(w, seed, cal, signals, 'bench', best, read('second.json'), render)
    first = (w/'single/forecast').read_bytes()[:4*15875936]
    r.check(r.sha256(first).hexdigest() ==
            '3f78c53d86cea54d3fd68832d92568c4906041080192657fefc2205039167f0e')
    for name in MENU:
        with (w/name/'forecast').open('rb') as f:
            r.check(f.read(len(first)) == first)
    from ..champions.native import verify_pinned
    verify_pinned(w/'winner.run', cal, w/'native.json', best['total'], best['sha'])
    return report


if __name__ == '__main__':
    import sys
    from pathlib import Path
    if len(sys.argv) == 1:
        print(audit())
    elif len(sys.argv) == 5:
        print(rebuild(*(Path(x).resolve() for x in sys.argv[1:])))
    else:
        raise SystemExit('expected no arguments or OUT SEED CALGARY SIGNALS')
