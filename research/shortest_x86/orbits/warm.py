"""Train both final corrections independently and switch only the emitted probability."""
from . import search
from .model import once
from .characters import render as shared

MENU = {'warm2':2, 'warm1':1, 'warm_neg':-1}


def render(name):
    src, trie = shared('single')
    if name == 'single':
        return src, trie
    src = once(src, '*active,finalP;', '*active[2],pred[2],finalP;')
    start = src.index('{active=correction[0];}')
    stop = src.index('U v=U(finalP*32768);', start)
    body = search.orbit(MENU[name], 3) + """
        for(unsigned j=0;j<2;j++){
            active[j]=correction[j?age:0];
            float t=z;
            for(int i=0;i<16;i++)t+=active[j][i]*hidden[i];
            t=t>8?8:t< -8?-8:t;
            gain.i=0x3f800000+int(t*8388608);
            x=(2*p+1)*gain.f;
            pred[j]=x/(x+(8191-2*p));
        }
        """
    src = src[:start] + body + src[stop:]
    src = once(src, 'U v=U(finalP*32768);', 'finalP=pred[file>=10];U v=U(finalP*32768);')
    src = once(src, 'for(int i=0;i<16;i++)active[i]+=(y-finalP)',
               'for(int j=0;j<2;j++)for(int i=0;i<16;i++)active[j][i]+=(y-pred[j])')
    return src, trie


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
    from .joint import grid as prior_grid
    full = prior_grid()
    for n,a in MENU.items():
        expected = full[f'a{a}d3']['forecast']['rows'][0]['groups'][1]
        if grid[n]['forecast']['rows'][0]['groups'][1] != expected:
            raise ValueError('second group differs from full training')
    return rows


def certificate(rows):
    tags = dict(single=0, **MENU)
    data = ',\n  '.join(f"(({tags[x['name']]},{str(x['columns']).lower()},{x['key']}),"
                       f"{x['main']},{x['packed']})" for x in rows)
    best = min(rows, key=lambda x:x['total'])
    return f"""import Warm
namespace Warm
def charges : List ((Int × Bool × Nat) × Nat × Nat) := [
  {data}]
def totals := charges.map fun x => Orbits.price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 16 := by decide
theorem attained : totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {best['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end Warm
"""


def audit():
    from .joint import read, HERE
    from ..suffix.audit import verify_native
    rows = check(read('warm.json'))
    if (HERE/'WarmPrices.lean').read_text() != certificate(rows):
        raise ValueError('stale certificate')
    best = min(rows,key=lambda x:x['total'])
    verify_native(best,read('warm-native.json'))
    return best


def rebuild(w, seed, cal, signals):
    from .joint import read
    from ..width_tiers.runner import rebuild as replay
    from ..tempering.build import r
    best = audit()
    report = replay(w, seed, cal, signals, 'bench', best, read('warm.json'), render)
    from .reference import compare
    for name, a in MENU.items():
        compare(w/(name+'-ref'), a, signals, w/name/'forecast', w/'single/forecast')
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
