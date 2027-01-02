"""Partition the fixed transformed traversal by causal correction-row evidence."""
from pathlib import Path
import json
from . import audit as prior
from .model import render as baseline, once
from ..suffix import bench
from ..width_tiers import repack

HERE = Path(__file__).resolve().parent
MENU = ('single_keep', 'harm', 'majority', 'soft', 'window')


def render(name):
    if name not in MENU:
        raise ValueError(name)
    src,trie = baseline('single_keep')
    if name == 'single_keep':
        return src,trie
    src = once(src, 'U fails=0', 'float evidence[16]; U previousFile=0; U fails=0')
    hook = 'U order=f[6]&255, file=f[6]>>8;'
    # A group ends at a document boundary when the support rule fires.
    # Clear evidence each document, including boundaries which keep all weights.
    vote = ''
    test = 'evidence[i]<0'
    if name in ('majority','window'):
        vote = 'int bad=0;for(float x:evidence)bad+=x<0;'
        test = 'bad>8&&evidence[i]<0'
    change = 'correction[0][i]*=.5f;' if name == 'soft' else 'correction[0][i]=0;'
    src = once(src, hook, hook + '''
        if(previousFile!=file){
            previousFile=file;
            ''' + vote + '''
            for(int i=0;i<16;i++){
                if(''' + test + '''){''' + change + '''}
                evidence[i]=0;
            }
        }''')
    if name == 'window':
        src = once(src,'U previousFile=0;', 'U clockBits=0; U previousFile=0;')
        src = once(src,'if(previousFile!=file){',
                   'if(previousFile!=file||clockBits==65536){clockBits=0;')
        src = once(src,'void learn(U y){', 'void learn(U y){++clockBits;')
    update = 'for(int i=0;i<16;i++)active[i]+=(y-finalP)*0.00390625f*hidden[i];'
    src = once(src, update, '''for(int i=0;i<16;i++){
        evidence[i]+=(y-finalP)*hidden[i]*active[i];
        active[i]+=(y-finalP)*0.00390625f*hidden[i];
    }''')
    return src,trie


def measure(out, seed, cal, signals, name):
    source = out/name
    bench.run(source,seed,cal,signals,[name],render)
    keys = repack.run(out/(name+'-keys'),source,name,render)
    return dict(forecast=json.loads((source/'results.json').read_text()),repack=keys)


def decisions(work, signals):
    """Instrument only the host probe. Require the same full forecast digest."""
    import hashlib
    import subprocess
    from ..suffix.screen import compile_model, signals as check_signals
    start = prior.r.clock()
    check_signals(signals)
    work.mkdir()

    def trace(name):
        src,trie = render(name)
        anchor = 'int bad=0;for(float x:evidence)bad+=x<0;'
        return once(src,anchor,anchor+'''
            unsigned mask=0;
            for(int i=0;i<16;i++)if(evidence[i]<0)mask|=1u<<i;
            fprintf(stderr,"%u %u\\n",file,mask);'''),trie

    compile_model(work,'window',trace)
    with (work/'trace').open('wb') as f:
        run = subprocess.run([work/'probe',signals,str(prior.r.N)],stdout=f,
                             stderr=subprocess.PIPE,check=True)
    with (work/'trace').open('rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    checks = [list(map(int,line.split())) for line in run.stderr.splitlines()]
    return dict(forecast=digest,checks=checks,cost=prior.r.elapsed(start))


def validate(grid):
    """Validate each packed pair. Two distinct policies may make identical decisions."""
    prior.r.check(list(grid) == list(MENU))
    prior.r.check(grid['single_keep'] == prior.read('grid')['single_keep'])
    rows = []
    for name in MENU:
        rows.extend(prior.check_grid({name:grid[name]}, [name], render, {}))
    return rows


def choose(rows):
    return min(rows, key=lambda x:x['total'])


def certificate(rows):
    def entry(row):
        plan = row['name']
        columns = str(row['columns']).lower()
        return f"((.{plan},{columns},{row['key']}),{row['main']},{row['packed']})"
    table = ',\n  '.join(map(entry,rows))
    winner = choose(rows)
    price = winner['total']
    return f"""import Selective
namespace Selective

def charges : List ((Policy × Bool × Nat) × Nat × Nat) := [
  {table}]
def totals := charges.map fun x => Inheritance.price x.2.1 x.2.2

theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 20 := by decide
theorem attained : totals[{rows.index(winner)}]? = some {price} ∧
    totals.all (fun n => decide ({price} ≤ n)) = true := by decide

theorem minimum (x : Nat) (inMenu : x ∈ totals) : {price} ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 x inMenu)

end Selective
"""


def diagnostics(out, grid):
    """Recover per-file costs and verify arithmetic readback for the four new plans."""
    import subprocess
    import tempfile
    from .diagnostics import ORDER
    start = prior.r.clock()
    result = {'single_keep':prior.read('loss')['loss']['single_keep']}
    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        exe = w/'trace'
        subprocess.run(['g++','-O3','-DFILE_LOSS','-I',out/'harm',
                        prior.r.X/'precision/trace.cpp','-o',exe],check=True)
        for name in MENU[1:]:
            source = out/name
            (w/'side').write_bytes((source/'side').read_bytes())
            raw = (source/'forecast').read_bytes()
            row = grid[name]['forecast']['rows'][0]
            prior.r.check(prior.r.sha256(raw).hexdigest()==row['forecast'])
            ids = raw[2::4]
            counts = [ids.count(i) for i in range(len(ORDER))]
            prior.r.check(ids == b''.join(bytes([i])*k for i,k in enumerate(counts)))
            with (source/'forecast').open('rb') as f:
                proc = subprocess.run([exe,'0','8'],cwd=w,stdin=f,capture_output=True,check=True)
            prior.r.check(json.loads(proc.stdout)==row['groups'])
            prior.r.check((w/'main').read_bytes()==(source/'main').read_bytes())
            result[name] = dict(zip(ORDER,map(float,proc.stderr.split()),strict=True))
    return dict(loss=result,counts=counts,cost=prior.r.elapsed(start))


def check_diagnostics(grid, stats, trace):
    from .diagnostics import ORDER
    check = prior.r.check
    counts = stats['counts']
    check(len(counts)==len(ORDER) and sum(counts)==prior.r.N and all(k>0 for k in counts))
    check(trace['forecast']==grid['window']['forecast']['rows'][0]['forecast'])
    checks = trace['checks']
    expected = [i for i,k in enumerate(counts)
                for _ in range((k-1)//65536 + int(i>0))]
    check([i for i,_ in checks]==expected)
    check(all(type(mask) is int and 0<=mask<65536 for _,mask in checks))
    check(stats['loss']['single_keep']==prior.read('loss')['loss']['single_keep'])
    for name in MENU:
        values = stats['loss'][name]
        check(list(values)==ORDER and all(x>0 for x in values.values()))
        if name != 'window':
            check(values['book1']==stats['loss']['single_keep']['book1'])
        groups = grid[name]['forecast']['rows'][0]['groups']
        for files,g in zip((ORDER[:10],ORDER[10:]),groups,strict=True):
            check(abs(sum(values[f] for f in files)-g['ideal_bytes'])<0.00005)
    return dict(checks=len(checks),cuts=sum(mask.bit_count()>8 for _,mask in checks),
                cleared=sum(mask.bit_count() for _,mask in checks if mask.bit_count()>8))


def audit():
    evidence = prior.read('selective')
    grid = evidence['grid']
    rows = validate(grid)
    prior.r.check((HERE/'SelectivePrices.lean').read_text() == certificate(rows))
    gate = check_diagnostics(grid,evidence['stats'],evidence['trace'])
    best = choose(rows)
    modified = choose(rows[4:])
    receipts = evidence['native']
    for label,row in [('control',choose(rows[:4])),('modified',modified)]:
        prior.verify_native(row,receipts[label])
    costs = [grid[n][part]['cost'] for n in MENU[1:] for part in ('forecast','repack')]
    costs.extend([evidence['stats']['cost'],evidence['trace']['cost']])
    prior.r.check(receipts['control']==prior.read('native')['single_keep'])
    costs.append(receipts['modified']['cost'])
    for attempt in evidence['interrupted']:
        prior.r.check(attempt['sha'] in (best['sha'],modified['sha'])
                      and attempt['status'] != 0 and not attempt['exact'])
        costs.append(attempt['cost'])
    prior.r.check(all(prior.cpu(cost)>0 for cost in costs))
    return dict(best=best,modified=modified,gate=gate,cpu=sum(map(prior.cpu,costs)))


def run(out, seed, cal, signals):
    from ..champions.native import verify_pinned
    out.mkdir()
    grid = {'single_keep':prior.read('grid')['single_keep']}
    for name in MENU[1:]:
        grid[name] = measure(out,seed,cal,signals,name)
    rows = validate(grid)
    stats = diagnostics(out,grid)
    trace = decisions(out/'inspect',signals)
    check_diagnostics(grid,stats,trace)
    prior.r.check(rows == validate(prior.read('selective')['grid']))
    prior.r.check((HERE/'SelectivePrices.lean').read_text() == certificate(rows))
    modified = choose(rows[4:])
    verify_pinned(out/(modified['name']+'-keys')/'winner.run',cal,out/'modified.json',
                  modified['total'],modified['sha'])
    prior.run(out/'control',seed,cal,signals,'native')
    return choose(rows)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['audit']:
        print(audit())
    elif len(sys.argv)==6 and sys.argv[1]=='bench':
        print(run(*(Path(p).resolve() for p in sys.argv[2:])))
    else:
        raise SystemExit('expected audit or bench OUT SEED CALGARY SIGNALS')
