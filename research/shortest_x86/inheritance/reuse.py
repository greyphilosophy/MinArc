"""Causal reuse of frozen correction weights from the preceding document."""
from pathlib import Path
import json
from . import audit as prior
from .model import render as baseline, once
from ..fisher.model import render as wide
from ..suffix import bench
from ..width_tiers import repack

HERE = Path(__file__).resolve().parent
MENU = ('base', 'single_keep', 'restore', 'blend', 'wide_restore', 'wide_blend')


def render(name):
    if name not in MENU:
        raise ValueError(name)
    if name == 'base':
        return wide('base')
    if name.startswith('wide_'):
        src, trie = wide('base')
        src = once(src, 'U fails=0', 'float frozen[8][16], score[8][16]; U previousFile=0, remaining=0; U fails=0')
        hook = 'U order=f[6]&255, file=f[6]>>8;'
        src = once(src, hook, hook + """
        if(previousFile!=file){
            previousFile=file;
            remaining=8192;
            for(int b=0;b<8;b++)for(int i=0;i<16;i++){
                frozen[b][i]=correction[b][i];
                score[b][i]=0;
            }
        }""")
        target = 'frozen[b][i]' if name == 'wide_restore' else '0.5f*(correction[b][i]+frozen[b][i])'
        update = 'for(int i=0;i<16;i++)active[i]+=(y-finalP)*0.00390625f*hidden[i];'
        src = once(src, update, """
        for(int i=0;i<16;i++){
            float g=(y-finalP)*hidden[i];
            if(remaining)score[fails&7][i]+=g*(frozen[fails&7][i]-active[i]);
            active[i]+=(y-finalP)*0.00390625f*hidden[i];
        }
        if(remaining && !--remaining){
            for(int b=0;b<8;b++)for(int i=0;i<16;i++)
                if(score[b][i]>0)correction[b][i]=""" + target + """;
        }""")
        return src, trie
    src, trie = baseline('single_keep')
    if name == 'single_keep':
        return src, trie
    src = once(src, 'U fails=0', 'U previousFile=0, remaining=0; U fails=0')
    hook = 'U order=f[6]&255, file=f[6]>>8;'
    src = once(src, hook, hook + """
        if(previousFile!=file){
            previousFile=file;
            remaining=8192;
            for(int i=0;i<16;i++){
                correction[1][i]=correction[0][i];
                correction[2][i]=0;
            }
        }""")
    target = 'correction[1][i]' if name == 'restore' else '0.5f*(active[i]+correction[1][i])'
    update = 'for(int i=0;i<16;i++)active[i]+=(y-finalP)*0.00390625f*hidden[i];'
    src = once(src, update, """
        for(int i=0;i<16;i++){
            float g=(y-finalP)*hidden[i];
            if(remaining)correction[2][i]+=g*(correction[1][i]-active[i]);
            active[i]+=(y-finalP)*0.00390625f*hidden[i];
        }
        if(remaining && !--remaining){
            for(int i=0;i<16;i++)
                if(correction[2][i]>0)active[i]=""" + target + """;
        }""")
    return src, trie

def measure(out, seed, cal, signals, name):
    source = out/name
    bench.run(source,seed,cal,signals,[name],render)
    keys = repack.run(out/(name+'-keys'),source,name,render)
    return dict(forecast=json.loads((source/'results.json').read_text()),repack=keys)



def controls():
    cell = json.loads((HERE.parent/'fisher/results.json').read_text())['grid']['base']
    return dict(base=dict(forecast=cell['forecast'], repack=cell['layouts']),
                single_keep=prior.read('grid')['single_keep'])


def validate(grid):
    prior.r.check(all(grid[n] == c for n, c in controls().items()))
    return prior.check_grid(grid, MENU, render, {})


def best(rows):
    return min(rows, key=lambda x: x['total'])


def inspect(work, signals):
    """Count actual selections on a host replay of the wide restore reader."""
    import subprocess
    from ..suffix.screen import compile_model, signals as check_signals
    start = prior.r.clock()
    check_signals(signals)
    work.mkdir()

    def trace(name):
        src, trie = render(name)
        hook = 'if(remaining && !--remaining){'
        return once(src, hook, hook + r"""
            int n=0;
            for(auto &row:score)for(float x:row)n+=x>0;
            fprintf(stderr,"%u %d\n",previousFile,n);"""), trie

    compile_model(work, 'wide_restore', trace)
    with (work/'trace').open('wb') as f:
        run = subprocess.run([work/'probe', signals, str(prior.r.N)], stdout=f,
                             stderr=subprocess.PIPE, check=True)
    digest = prior.r.sha256((work/'trace').read_bytes()).hexdigest()
    checks = [list(map(int, line.split())) for line in run.stderr.splitlines()]
    return dict(forecast=digest, checks=checks, cost=prior.r.elapsed(start))


def certificate(rows):
    def entry(row):
        plan = row['name']
        columns = str(row['columns']).lower()
        return f"((.{plan},{columns},{row['key']}),{row['main']},{row['packed']})"
    table = ',\n  '.join(map(entry, rows))
    winner = best(rows)
    price = winner['total']
    return f"""import WeightReuse
namespace WeightReuse

def charges : List ((Plan × Bool × Nat) × Nat × Nat) := [
  {table}]
def totals := charges.map fun x => Inheritance.price x.2.1 x.2.2

theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 24 := by decide
theorem attained : totals[{rows.index(winner)}]? = some {price} ∧
    totals.all (fun n => decide ({price} ≤ n)) = true := by decide

theorem minimum (x : Nat) (inMenu : x ∈ totals) : {price} ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 x inMenu)

end WeightReuse
"""


def audit():
    data = prior.read('reuse')
    grid = data['grid']
    rows = validate(grid)
    check = prior.r.check
    check((HERE/'ReusePrices.lean').read_text() == certificate(rows))
    trace = data['trace']
    check(trace['forecast'] == grid['wide_restore']['forecast']['rows'][0]['forecast'])
    check([f for f, count in trace['checks']] == list(range(1, 12)))
    check(all(type(count) is int and 0 <= count <= 128 for _, count in trace['checks']))
    costs = [grid[n][part]['cost'] for n in MENU[2:] for part in ('forecast', 'repack')]
    costs.append(trace['cost'])
    for key, subset in [('control', rows[:8]), ('modified', rows[8:]),
                        ('wide', rows[16:])]:
        receipt = data[key]
        prior.verify_native(best(subset), receipt)
        costs.append(receipt['cost'])
    for failure in data.get('interrupted', []):
        check(failure['sha'] in {best(rows[:8])['sha'], best(rows[8:])['sha'], best(rows[16:])['sha']}
              and failure['status'] != 0 and not failure['exact'])
        costs.append(failure['cost'])
    check(all(prior.cpu(c) > 0 for c in costs))
    return dict(best=best(rows), modified=best(rows[8:]),
                selections=sum(k for _, k in trace['checks']), cpu=sum(map(prior.cpu, costs)))


def run(out, seed, cal, signals):
    from ..champions.native import verify_pinned
    out.mkdir()
    grid = controls()
    for name in MENU[2:]:
        grid[name] = measure(out, seed, cal, signals, name)
    rows = validate(grid)
    expected = prior.read('reuse')
    prior.r.check(rows == validate(expected['grid']))
    trace = inspect(out/'inspect', signals)
    for key in ['forecast', 'checks']:
        prior.r.check(trace[key] == expected['trace'][key])
    for key, subset in [('control', rows[:8]), ('modified', rows[8:]),
                        ('wide', rows[16:])]:
        row = best(subset)
        name = row['name']
        if key == 'control':
            cell = measure(out, seed, cal, signals, name)
            rebuilt = prior.check_grid({name: cell}, [name], render, {})
            prior.r.check(rebuilt == [r for r in subset if r['name'] == name])
        verify_pinned(out/(name+'-keys')/'winner.run', cal, out/(key+'.json'),
                      row['total'], row['sha'])
    return best(rows)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['audit']:
        print(audit())
    elif len(sys.argv) == 6 and sys.argv[1] == 'bench':
        print(run(*(Path(p).resolve() for p in sys.argv[2:])))
    else:
        raise SystemExit('expected audit or bench OUT SEED CALGARY SIGNALS')
