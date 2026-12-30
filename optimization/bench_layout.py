"""Calgary controls. Only this benchmark knows the reference layout."""
from pathlib import Path
from time import process_time,monotonic
import json
import os
import resource
import sys

import minarc
from . import layout
from .insufficiency import files,ORDER

KEYS = ('O','OR','N','N2','S','NS')


def spec(entries):
    keys = [k for k,_ in entries]
    order = [keys.index(k) for k in ORDER]
    def plan(numeric,picture):
        trees = [['id'] for _ in keys]
        trees[keys.index('pic')] = picture
        trees[keys.index('geo')] = numeric
        return dict(order=order,trees=trees)
    def numeric(op):
        return ['split',200,['id'],['then',op,['lanes',4]]]
    rows = ['rows',216]
    spatial = ['then',rows,['spatial',216]]
    plans = [
        plan(['id'],['choice',['id'],rows]),
        plan(numeric(['choice',['numeric',1],['numeric',2]]),rows),
        plan(['choice',['id'],numeric(['numeric',1])],spatial)]
    return dict(lengths=[len(x) for _,x in entries],plans=plans)


def meter():
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (monotonic(),process_time()+child.ru_utime+child.ru_stime)


def elapsed(start):
    now = meter()
    return dict(wall_s=round(now[0]-start[0],4),cpu_s=round(now[1]-start[1],4),
                peak_process_KiB=max(resource.getrusage(w).ru_maxrss for w in
                                     (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)))


def trial(key,folder,root):
    os.environ['OMP_NUM_THREADS']='1'
    os.environ['OMP_STACKSIZE']='32M'
    start = meter()
    entries = files(folder)
    x = b''.join(b for _,b in entries)
    recipe = spec(entries)
    wire = layout.programs(layout.generate(recipe),len(x))[KEYS.index(key)]
    packet,report = layout.offer(x,wire,lambda y:minarc.outcomes(y,root,True))
    (root/key).write_bytes(packet)
    report['encode'] = elapsed(start)
    print(key,report,flush=True)
    start = meter()
    y = layout.recover((root/key).read_bytes(),len(x),lambda b:minarc.read_outcome(b,root))
    layout.check(x==y)
    report['decode'] = elapsed(start)
    report['exact_bytes'] = len(y)
    report['sha256'] = minarc.digest(root/key)
    (root/(key+'.json')).write_text(json.dumps(report))


if __name__=='__main__':
    trial(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]).resolve())
