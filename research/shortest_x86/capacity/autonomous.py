"""Anytime architecture search. Budgets govern admission of new batches."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import time

from . import discovery as d
from . import dual


def valid(p):
    if not isinstance(p, (tuple, list)) or len(p) != 4 or not all(type(x) is int for x in p):
        return False
    m,k,w,r = p
    return ((m,k) in [(0,1),(2,2),(3,2),(4,2),(5,4)] or
            (m == 1 and k in (2,4,8,16,32))) and 1 <= w <= 256 and k*w <= 1024 and 1 <= r <= 16


def edits(p, step):
    m,k,w,r = p
    # Change expert count with and without holding aggregate width fixed.
    for n in (k*2, k//2):
        if n >= 1:
            yield (int(n>1), n, max(1,round(k*w/n)), r)
            yield (int(n>1), n, w, r)
    for sign in (1,-1):
        yield m,k,w,r+sign
        yield m,k,w+sign*step,r
    for dw in (-step,step):
        for dr in (-1,1):
            yield m,k,w+dw,r+dr
    for mode,n in [(5,4),(4,2),(2,2),(3,2),(0,1)]:
        yield mode,n,w,r


def propose(seeds, rows, batch, iteration):
    seen = {tuple(x['plan']) for x in rows}
    ranked = sorted(rows,key=lambda x:min(x['sizes']))
    queue = list(seeds)
    if ranked:
        # Retain an alternative topology and rotate the edit priority.
        champ = ranked[0]['plan']
        alt = next((x['plan'] for x in ranked if x['plan'][:2]!=champ[:2]),champ)
        for p in [champ,alt]+[x['plan'] for x in ranked[1:]]:
            moves = list(edits(p,max(1,p[2]//(4 << (iteration%4)))))
            shift = (iteration*3)%len(moves)
            queue.extend(moves[shift:]+moves[:shift])
    result = []
    for p in queue:
        if valid(p) and tuple(p) not in seen:
            result.append(list(p))
            seen.add(tuple(p))
            if len(result)==batch:
                break
    return result


def seeds_for(data, memory):
    # Only plan hints cross runs. Always rebuild and charge actual input costs.
    key = f'{len(data).bit_length()}-{len(set(data[:4096]))//64}'
    hints = json.loads(memory.read_text()) if memory and memory.exists() else {}
    prior = json.loads(d.MODEL.with_name('discovery-book1.json').read_text())
    seed = prior['rows'][prior['selected']]['plan']
    if len(data)<32768:
        seed = [1,4,16,4]
    return key,hints,[hints.get(key),seed]


def explore(data,jobs,batches,seconds,memory):
    if not 0<len(data)<=1<<26 or jobs<1 or batches<1 or seconds<=0:
        raise ValueError('invalid search budget or input')
    key,hints,seeds = seeds_for(data,memory)
    rows = []
    start = time.monotonic()
    with ThreadPoolExecutor(jobs) as pool:
        for i in range(batches):
            if i and time.monotonic()-start>=seconds:
                break
            if not rows:
                p = next(p for p in seeds if valid(p))
                seeds += list(edits(p,max(1,p[2]//4)))
            plans = propose(seeds if not rows else [], rows,jobs,i)
            if not plans:
                break
            rows.extend(pool.map(lambda p:d.measure(data,p),plans))
    return rows,key,hints


def proof(rows,idx):
    return d.certificate(rows,idx,adaptive=True)


def finish(data, rows, key, hints, memory):
    idx = d.lean('def rows : List Row := '+d.literal(rows)+'\n#eval pick rows\n', evaluate=True)
    d.lean(proof(rows,idx))
    fast,info = dual.standalone.choose(data)
    best = rows[idx]
    if len(fast) <= min(best['sizes']):
        blob = fast
        name = info['selected']
    else:
        m,k,w,r = best['plan']
        blob,actual = dual.build_plan(data,str(best['plan']),(m,k,w),rate64=r,verify=False)
        if actual['sha256'] != best['sha256'] or len(blob)!=min(best['sizes']):
            raise ValueError('winner changed')
        name = best['plan']
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp)/'verified'
        dual.standalone.write(image,blob)
        dual.replay(image,data)
    if memory:
        hints[key] = best['plan']
        memory.write_text(json.dumps(hints))
    return blob, dict(input_sha256=dual.sfx.sha(data), neural_index=idx,
                      fast=info['selected'], fast_bytes=len(fast), selected=name,
                      total=len(blob), verified=dual.sfx.sha(blob), rows=rows,
                      scope='measured plans only', global_gap=None)


def search(data,jobs=1,batches=8,seconds=300,memory=None):
    return finish(data,*explore(data,jobs,batches,seconds,memory),memory)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--batches',type=int,default=8)
    parser.add_argument('--seconds',type=float,default=300)
    parser.add_argument('--memory',type=Path)
    args = parser.parse_args()
    if args.memory and args.memory.resolve() in (args.source.resolve(),
            args.output.resolve() if args.output else None):
        parser.error('memory must have a separate path')
    blob,report = search(args.source.read_bytes(),args.jobs,args.batches,args.seconds,args.memory)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
