"""Exhaustive, causal rank-prior search on the freestanding binary reader."""
import hashlib
import json
import math
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from optimization import sfx

CORPUS = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def grid():
    rows = [[4096//(r+q)**s for r in range(8)]
            for s in (1,2) for q in (1,4)]
    totals = list(map(sum,rows))
    costs = [[round(256*math.log2(sum(row)/x)) for x in row] for row in rows]
    return rows,totals,costs


def costs():
    return grid()[2]


def tables():
    rows,totals,costs=grid()
    return ''.join('static const unsigned '+name+'='+json.dumps(value).replace(
        '[','{').replace(']','}')+';\n' for name,value in
        [('weights[4][8]',rows),('total[4]',totals),('loss[4][8]',costs)])


def trial(w,data,mode):
    start=sfx.cpu()
    flags=['-DMASK=65535','-DDELTA=0']
    if mode:
        flags.extend([f'-DMINARC_HURWITZ={mode}','-I',w,'-I',HERE])
    sfx.tool(w,'gcc','-O3',*flags,sfx.BASE/'encode.c','-o','encode')
    built=sfx.cpu()
    payload=sfx.tool(w,'./encode',str(len(data)),'65535','0',data=data)
    encoded=sfx.cpu()
    (w/'payload').write_bytes(payload)
    sfx.tiny(w,len(data),flags)
    linked=sfx.cpu()
    image=(w/'image').read_bytes()
    with tempfile.TemporaryDirectory() as clean:
        path=Path(clean)/'reader'
        path.write_bytes(image)
        path.chmod(0o700)
        if sfx.tool(Path(clean),'./reader')!=data:
            raise ValueError('standalone mismatch')
    done=sfx.cpu()
    return dict(mode=mode,payload=len(payload),reader=len(image)-len(payload),
                total=len(image),sha256=hashlib.sha256(image).hexdigest(),
                compile_cpu=built-start+linked-encoded,encode_cpu=encoded-built,
                verify_cpu=done-linked),image


def bench(data,output=None):
    start=time.monotonic()
    cpu=sfx.cpu()
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        (w/'tables.h').write_text(tables())
        while len(rows)<16:
            mode=priority(rows)
            row,image=trial(w,data,mode)
            print(mode,row['total'],file=sys.stderr,flush=True)
            if not rows or (row['total'],mode)<min((r['total'],r['mode']) for r in rows):
                winner=image
            rows.append(row)
    if output:
        with output.open('xb') as f:
            f.write(winner)
        output.chmod(0o700)
    return dict(corpus=sfx.sha(data),rows=rows,cpu=sfx.cpu()-cpu,
                wall=time.monotonic()-start,
                max_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


def priority(rows):
    # Rank program edits by Hamming radius around the current champion.
    # Fit the distribution to the radii of earlier strict improvements.
    scores=[0]*4
    best=None
    for row in rows:
        if best and row['total']<best['total']:
            r=(row['mode']^best['mode']).bit_count()
            for j,cost in enumerate(costs()):
                scores[j]+=cost[r]
        if not best or row['total']<best['total']:
            best=row
    active=min(range(4),key=scores.__getitem__)
    pending=set(range(16))-{r['mode'] for r in rows}
    if not best:
        return 0
    # Price the radius and enumerate uniformly within each shell.
    def key(m):
        radius=(m^best['mode']).bit_count()
        return (costs()[active][radius]+round(256*math.log2(math.comb(4,radius))),m)
    return min(pending,key=key)


def audit(report):
    rows=report['rows']
    if report['corpus']!=CORPUS or sorted(r['mode'] for r in rows)!=list(range(16)):
        raise ValueError('bad corpus or incomplete universe')
    for row in rows:
        if (row['total']!=row['reader']+row['payload'] or
                min(row['reader'],row['payload'])<=0 or
                len(bytes.fromhex(row['sha256']))!=32):
            raise ValueError('invalid price or digest')
    return min(rows,key=lambda r:(r['total'],r['mode']))


def run(args):
    if args.corpus:
        data=args.corpus.read_bytes()
        if sfx.sha(data)!=CORPUS:
            raise ValueError('expected pinned Calgary concatenation')
        report=bench(data,args.output)
        audit(report)
        return report
    if args.output:
        raise ValueError('supply corpus to rebuild')
    return audit(json.loads((HERE/'results.json').read_text()))


def certificate(report):
    winner=audit(report)
    rows=sorted(report['rows'],key=lambda row:row['mode'])
    pairs=', '.join(f"({r['reader']},{r['payload']})" for r in rows)
    return f"""
namespace Hurwitz
def prices : List (Nat × Nat) := [{pairs}]
def cost (m : Fin 16) : Nat :=
  let p := prices[m.val]!
  p.1 + p.2

theorem measuredMinimum : prices.length = 16 ∧
    cost {winner['mode']} = {winner['total']} ∧
    ∀ m : Fin 16, cost {winner['mode']} ≤ cost m := by decide +kernel
end Hurwitz
"""
