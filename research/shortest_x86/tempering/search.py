"""Anneal causal post-mixer parameters. Price both layouts for each finalist."""
import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path

from .build import PIN, bank, link, r, setup

# Numeric literals in the shared encoder and freestanding reader.
SEED = (1023, 7, 16, 0.00390625, 1.90625, 2.125, 5.875, 50100, 103617, 1.0)
DOMAINS = (
    (255, 511, 767, 895, 959, 991, 1007, 1015, 1019, 1021, 1022, 1023),
    (1, 3, 5, 6, 7), (4, 8, 12, 14, 15, 16),
    tuple(i/4096 for i in range(10, 23)),
    tuple(i/32 for i in range(55, 68)),
    tuple(i/32 for i in range(62, 75)),
    tuple(i/32 for i in range(182, 195)),
    range(1 << 16), range(1 << 18),
    tuple(i/32 for i in range(28, 37)),
)
PATTERNS = ('hist&1023', 'active=correction[fails&7]', 'i<16;i++)',
            '0.00390625f', '1.90625f', '2.125f', '5.875f',
            '50100>>j', '103617>>k', '(1.0f)*features[16]')


def source(plan=None):
    src = bank.synthesize('control')
    if plan is None:
        src = 'static float cfg[10];\n' + src
    else:
        r.check(len(plan) == len(SEED))
    for i, (pattern, default) in enumerate(zip(PATTERNS, SEED)):
        literal = str(default)
        floating = isinstance(default, float)
        if floating:
            literal += 'f'
        if plan is None:
            value = f'cfg[{i}]' if floating else f'int(cfg[{i}])'
        else:
            r.check(type(plan[i]) is type(default) and plan[i] in DOMAINS[i])
            value = str(plan[i]) + ('f' if floating else '')
        r.check(src.count(pattern) == (2 if i == 2 else 1))
        src = src.replace(pattern, pattern.replace(literal, value))
    return src


def mutate(plan, rng):
    i = rng.randrange(len(plan))
    if i in (7, 8):
        x = plan[i] ^ (1 << rng.randrange(16 if i == 7 else 18))
    else:
        x = rng.choice([x for x in DOMAINS[i] if x != plan[i]])
    return plan[:i] + (x,) + plan[i+1:]


def screen(w, cache):
    probe = (r.HERE/'measure.cpp').read_text()
    key = 'assert(argc==4 || argc==5);'
    r.check(probe.count(key) == 1)
    probe = probe.replace(key, 'assert(argc==14); for(int j=0;j<10;j++) cfg[j]=atof(argv[j+4]);')
    (w/'probe.cpp').write_text(probe)
    (w/'adaptive_expert.h').write_text(source())
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',r.HERE,
                    w/'probe.cpp','-o',w/'probe'],check=True)

    def loss(p,n):
        args = [w/'probe',cache/'signals',cache/'levels',str(n),*map(str,p)]
        return float(subprocess.check_output(args).splitlines()[0])

    rng = random.Random(116)
    n = 262144
    current = SEED
    scores = {current: loss(current,n)}
    path = []
    for j in range(240):
        p = mutate(current,rng)
        if p not in scores:
            scores[p] = loss(p,n)
        t = 1.5 * (0.015/1.5)**(j/239)
        accept = scores[p] <= scores[current] or rng.random() < math.exp((scores[current]-scores[p])/t)
        if accept:
            current = p
        path.append([p,scores[p],accept])
    # Recheck on a longer causal prefix, preserving the single-edit neighborhood.
    near = [p for p in scores if sum(a!=b for a,b in zip(SEED,p)) == 1]
    pools = [sorted(scores,key=scores.get)[:20],sorted(near,key=scores.get)[:8]]
    stage = dict.fromkeys([SEED,*pools[0],*pools[1]])
    # Prefix annealing can converge to nearly identical specialists.
    # Include symmetric rate perturbations around the incumbent as controls.
    for i in (3,4,5,6,9):
        center = DOMAINS[i].index(SEED[i])
        for delta in (-1,1):
            p = SEED[:i]+(DOMAINS[i][center+delta],)+SEED[i+1:]
            stage[p] = None
            if p not in scores:
                scores[p] = loss(p,n)
    longer = {p:loss(p,n*8) for p in stage}
    ranked = sorted(list(stage)[1:],key=longer.get)
    singles = [p for p in ranked if sum(a!=b for a,b in zip(SEED,p)) == 1]
    joint = [p for p in ranked if p not in singles]
    finalists = [SEED,*singles[:6],*joint[:2]]
    (w/'screen.json').write_text(json.dumps(dict(initial=scores[SEED],path=path,
        longer=list(longer.items()),finalists=finalists)))
    return [(p,scores[p],longer[p]) for p in finalists]


def search(w,cache,seed,cal):
    start = r.clock()
    w.mkdir()
    sys.path.insert(0,str(r.X/'classes'))
    from branch_search import CACHE
    for name, expected in CACHE.items():
        with (cache/name).open('rb') as f:
            r.check(hashlib.file_digest(f,'sha256').hexdigest()==expected)
    packet = setup(w,seed,cal)
    subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    finalists = screen(w,cache)
    data = dict(screen=r.elapsed(start),rows=[])
    print(finalists,flush=True)
    best = math.inf
    for p,short,long in finalists:
        t = r.clock()
        src = source(p)
        for n,expected in [(262144,short),(2097152,long)]:
            r.check(r.measure(w,cache,src,n)[0] == expected)
        r.measure(w,cache,src,r.N)
        trace = r.sha256((w/'forecast').read_bytes()).hexdigest()
        for columns in (True,False):
            elf,row = link(w,packet,columns,src)
            r.check(row['total']==61595+row['main']+row['packed'])
            if p==SEED and columns:
                r.check(row['sha']==PIN)
            if len(elf)<best:
                best=len(elf)
                (w/'winner.run').write_bytes(elf)
            data['rows'].append(dict(row,plan=p,short=short,long=long,trace=trace))
            print(row,flush=True)
        data['rows'][-1]['pair_cost']=r.elapsed(t)
        data['cost']=r.elapsed(start)
        (w/'results.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    search(*(Path(x).resolve() for x in sys.argv[1:]))
