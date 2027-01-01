"""Compile boundary schedules from archived matched-control losses."""
from pathlib import Path
import json
from . import audit as prior
from .diagnostics import ORDER
from .model import render as baseline, once
from ..suffix import bench
from ..width_tiers import repack

MENU = ('single_keep', 'reset', 'half', 'restore', 'mixed')
HERE = Path(__file__).resolve().parent


def schedule(name):
    if name not in MENU:
        raise ValueError(name)
    if name == 'single_keep':
        return {}
    loss = prior.read('loss')['loss']
    gains = [loss['single_keep'][f]-loss['single_state'][f] for f in ORDER]
    actions = {}
    for i, gain in enumerate(gains):
        if i and gain > 0:
            actions[i] = {'reset':'zero', 'half':'half', 'restore':'restore',
                          'mixed':'zero' if gain >= 4 else 'half'}[name]
    if name == 'mixed':
        # Halve the correction row only on entry to the binary group.
        actions[10] = 'joint'
    return actions


def render(name):
    src, trie = baseline('single_keep')
    actions = schedule(name)
    if not actions:
        return src, trie
    save = 'restore' in actions.values()
    fields = 'U previousFile=0; '
    if save:
        fields += 'float savedState[64]; '
    src = once(src, 'U fails=0', fields+'U fails=0')
    hook = 'U order=f[6]&255, file=f[6]>>8;'
    code = 'if(previousFile!=file){previousFile=file;'
    if save:
        code += 'Vector last=state;'
    for action in sorted(set(actions.values())):
        mask = sum(1 << i for i,a in actions.items() if a == action)
        body = {'zero':'state=Vector{};',
                'half':'for(float &x:state.v)x*=.5f;',
                'restore':'for(int i=0;i<64;i++)state.v[i]=savedState[i];',
                'joint':'for(float &x:state.v)x*=.5f;for(float &x:correction[0])x*=.5f;'}[action]
        code += f'if(({mask}u>>file)&1u){{{body}}}'
    if save:
        code += 'for(int i=0;i<64;i++)savedState[i]=last.v[i];'
    return once(src,hook,hook+code+'}'), trie


def measure(out, seed, cal, signals, name):
    source = out/name
    bench.run(source,seed,cal,signals,[name],render)
    keys = repack.run(out/(name+'-keys'),source,name,render)
    return dict(forecast=json.loads((source/'results.json').read_text()),repack=keys)


def certificate(rows):
    def entry(x):
        return f"((.{x['name']},{str(x['columns']).lower()},{x['key']}),{x['main']},{x['packed']})"
    table = ',\n  '.join(map(entry, rows))
    best = choose(rows)
    return f"""import Transitions
namespace Transitions
def charges : List ((Plan × Bool × Nat) × Nat × Nat) := [
  {table}]
def totals := charges.map fun x => Inheritance.price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 20 := by decide
theorem attained : totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {best['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end Transitions
"""


def choose(rows):
    return min(rows, key=lambda x: x['total'])


def validate(grid):
    rows = prior.check_grid(grid, MENU, render, {})
    prior.r.check(grid['single_keep'] == prior.read('grid')['single_keep'])
    return rows


def audit():
    rows = validate(prior.read('transitions'))
    prior.r.check((HERE/'TransitionPrices.lean').read_text() == certificate(rows))
    reports = prior.read('transition-native')
    for group, key in [(rows[:4], 'control'), (rows[4:], 'modified')]:
        prior.verify_native(choose(group), reports[key])
    return choose(rows)


def run(out, seed, cal, signals):
    from concurrent.futures import ProcessPoolExecutor
    from ..champions.native import verify_pinned
    out.mkdir()
    grid = {'single_keep':prior.read('grid')['single_keep']}
    with ProcessPoolExecutor(3) as pool:
        jobs = {n:pool.submit(measure,out,seed,cal,signals,n) for n in MENU[1:]}
        grid.update({n:j.result() for n,j in jobs.items()})
    (out/'grid.json').write_text(json.dumps(grid,indent=2)+'\n')
    rows = validate(grid)
    prior.r.check(rows == validate(prior.read('transitions')))
    best = choose(rows[4:])
    verify_pinned(out/(best['name']+'-keys')/'winner.run',cal,out/'modified.json',
                  best['total'],best['sha'])
    if choose(rows)['name'] == 'single_keep':
        prior.run(out/'control',seed,cal,signals,'native')
    return choose(rows)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['audit']:
        print(audit())
    elif len(sys.argv) == 6 and sys.argv[1] == 'bench':
        print(run(*(Path(x).resolve() for x in sys.argv[2:])))
    else:
        raise SystemExit('expected audit or bench OUT SEED CALGARY SIGNALS')
