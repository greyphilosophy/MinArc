"""Full-trace Fibonacci routing on the joint neural reader."""
import json
from functools import cache
import subprocess
from pathlib import Path
from ..capacity.audit import snapshot
from ..compact_routes.proof import CONTROL
from ..joint_windows.reader import HERE as JOINT, build, digest, once, r

HERE = Path(__file__).resolve().parent


def code(n):
    if not 1 <= n <= 8:
        raise ValueError(n)
    word = 0
    for i,w in reversed(list(enumerate((1,2,3,5,8)))):
        if w <= n:
            word |= 1 << i
            n -= w
    return word | (1 << word.bit_length())


def order(lo, hi):
    if hi <= lo:
        return
    a,b = 1,2
    while b < hi-lo:
        a,b = b,a+b
    mid = lo+a-1
    yield mid
    yield from order(lo,mid)
    yield from order(mid+1,hi)


def select(old, costs):
    return min((c,i) for i,c in enumerate([old,*costs]))


def specialize(src):
    router = (JOINT/'router.h').read_text()
    prefix = router.split('struct Router {')[0]
    return once(src, router, prefix+(HERE/'router.h').read_text()+'}\n')


class Format:
    six = True
    width = 8
    specialize = staticmethod(specialize)

    def encode(self, mask):
        return mask.to_bytes(8,'little')

    def load(self, offset):
        return f'__builtin_memcpy(&policy,packet+{offset},8);'


def measure(w,seed,upper,routed):
    start = r.clock()
    w.mkdir()
    hashes = {x['name']:x['trace'] for x in snapshot()['full']}
    for name,path in [('upper',upper),('routed',routed)]:
        r.check(digest(path.read_bytes()) == hashes[name])
    packed,link = build(w,seed,six=True,codec=Format())
    (w/'generated.h').write_text(specialize((JOINT/'router.h').read_text()))
    subprocess.run(['g++','-O3','-DSIX_WINDOWS','-I',w,HERE/'scan.cpp','-o',w/'scan'],check=True)
    data = dict(packed=packed,build=r.elapsed(start),rows=[])
    for mode in range(2):
        @cache
        def score(i):
            word = code(i+1)
            t = r.clock()
            index = word | (mode << word.bit_length())
            with upper.open('rb') as f:
                raw = subprocess.check_output([w/'scan',routed,str(index)],cwd=w,stdin=f,text=True)
            cells = [list(map(int,line.split())) for line in raw.splitlines()]
            mask = sum((b<a)<<k for k,(a,b) in enumerate(cells))
            main = (w/'main').read_bytes()
            blob = link(index,mask,main)
            (w/f'{index}.run').write_bytes(blob)
            row = dict(index=index,mask=mask,main=len(main),total=len(blob),
                       sha=digest(blob),cost=r.elapsed(t),cells=cells)
            data['rows'].append(row)
            (w/'results.json').write_text(json.dumps(data,indent=1)+'\n')
            print(index,len(blob),flush=True)
            return len(blob)

        bracket(score)
        # Neither rounding nor the observed neural scores guarantee a single valley.
        for i in order(0,8):
            score(i)
    return data


def bracket(score):
    """Fibonacci search over eight scales. No pruning without unimodality."""
    lo,hi = 0,8
    while hi-lo > 2:
        a,b = 1,2
        while b < hi-lo:
            a,b = b,a+b
        u,v = hi-a,lo+a-1
        if u >= v:  # overlapping probes in a short bracket
            break
        if score(u) < score(v):
            hi = v+1
        elif score(v) < score(u):
            lo = u
        else:
            break
    return min(range(lo,hi),key=score)


def validate(data):
    rows = data['rows']
    r.check(type(data["packed"]) is int and data["packed"] > 0)
    by_id = {row['index']:row for row in rows}
    r.check(len(by_id)==len(rows)==16)
    floors = []
    for i in range(8):
        word = code(i+1)
        for mode in range(2):
            index = word | (mode << word.bit_length())
            r.check(index in by_id)
            row = by_id[index]
            cells = row['cells']
            r.check(len(cells)==64 and all(len(p)==2 and all(
                type(x) is int and x>=0 for x in p) for p in cells))
            r.check(list(map(sum,zip(*cells)))==[66235176952677,66251196722451])
            r.check(row['mask']==sum((b<a)<<k for k,(a,b) in enumerate(cells)))
            # The final vote may split a history differently, but the other
            # five are identical in both models at the same scale.
            projection = [tuple(map(sum,zip(cells[k],cells[k+32]))) for k in range(32)]
            if mode == 0:
                reference = projection
            else:
                r.check(reference == projection)
            q = sum(map(min,cells))
            floors.append(q)
            r.check(q<=row['main']*2**27)
            r.check(row['total']==61369+data['packed']+12+row['main'])
    best = min(rows,key=lambda row:row['total'])
    r.check((best['main']-1)*2**27 < min(floors))
    return best,floors


def certify(data):
    import tempfile
    best,floors = validate(data)
    src = (JOINT.parent/'quant'/'Envelope.lean').read_text()
    for name in ('Fibonacci','Bound'):
        src += '\n'+'\n'.join(line for line in (HERE/f'{name}.lean').read_text().splitlines()
                            if not line.startswith('import '))+'\n'
    src += f"""
namespace FibRoute
theorem measured : ∀ q ∈ ({floors} : List Nat),
    ({best['main']}-1)*134217728 < q := by decide
theorem minimum : min 569173 (61369+{data['packed']}+12+{best['main']}) =
    {min(569173,best['total'])} := by decide
end FibRoute
"""
    with tempfile.TemporaryDirectory() as td:
        file = Path(td)/'Check.lean'
        file.write_text(src)
        subprocess.run(['lean','-j2','-DwarningAsError=true',file],check=True)


def audit(data):
    from ..suffix.audit import verify_native
    from ..suffix.runner import cpu
    best,_ = validate(data)
    verify_native(dict(sha=CONTROL),data['base'])
    verify_native(best,data['native'])
    certify(data)
    price,index = select(569173,[x['total'] for x in data['rows']])
    return dict(fibonacci=best['total'],main=best['main'],packed=data['packed'],
                fixed=61369,header=12,minimum=price,selected=index,
                search_cpu=cpu(data['build'])+sum(cpu(x['cost']) for x in data['rows']),
                native_cpu=cpu(data['native']['cost']),base_cpu=cpu(data['base']['cost']))


def main():
    import argparse
    from ..champions.native import verify_pinned
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    commands.add_parser('audit')
    bench = commands.add_parser('bench')
    for key in ('folder','seed','upper','routed','calgary','control'):
        bench.add_argument(key,type=lambda p:Path(p).resolve())
    args = parser.parse_args()
    if args.action=='audit':
        data = json.loads((HERE/'results.json').read_text())
    else:
        w = args.folder
        data = measure(w,args.seed,args.upper,args.routed)
        best,_ = validate(data)
        verify_pinned(args.control,args.calgary,w/'base.json',569173,CONTROL)
        verify_pinned(w/f"{best['index']}.run",args.calgary,w/'native.json',
                      best['total'],best['sha'])
        for key in ('base','native'):
            data[key] = json.loads((w/f'{key}.json').read_text())
        (w/'results.json').write_text(json.dumps(data,indent=1)+'\n')
    print(json.dumps(audit(data),indent=2))
