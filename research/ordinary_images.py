"""Materialize every ordinary member offer once, before either image search."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time


def offer(job):
    lab, raw, op = job
    d = lab/'ordinary'/raw.name
    d.mkdir(exist_ok=True)
    core = lab/'control/core'
    commands = {'packet': [sys.executable,core/'pack.py',raw,d/'packet'],
                'online': [core/'online','pair',raw,d/'expert'],
                'joint': [core/'joint','c',raw]}
    dest = d/('pack.log' if op == 'packet' else op)
    start = time.monotonic()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    with dest.open('wb') as stream, (d/(op+'.log')).open('wb') as log:
        subprocess.run(commands[op],stdout=stream,stderr=log,cwd=d,check=True,
                       env=dict(os.environ,OMP_NUM_THREADS='1'))
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    info = dict(cpu=round(used.ru_utime+used.ru_stime-before.ru_utime-before.ru_stime,6),
                wall=round(time.monotonic()-start,6),process_peak_kib=used.ru_maxrss)
    files = [op,'expert'] if op=='online' else [op]
    info['sizes'] = {f:(d/f).stat().st_size for f in files}
    assert min(info['sizes'].values())>0
    (d/(op+'.json')).write_text(json.dumps(info))
    print(raw.name,op,info,flush=True)


def inputs(lab):
    return [lab.parent/'Calgary',lab.parent/'Canterbury']+sorted((lab/'sources').iterdir(),key=lambda p:-p.stat().st_size)


def jobs(raw):
    return ['packet']+(['online'] if raw.stat().st_size>=4096 else [])+(['joint'] if raw.stat().st_size>=32768 else [])


if __name__=='__main__':
    lab=Path(sys.argv[1]).resolve()
    (lab/'ordinary').mkdir(exist_ok=True)
    rows=json.loads(Path('evidence/image-models.json').read_text())['rows']
    sources=inputs(lab)
    assert {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources} == {r['source']:r['sha256'] for r in rows}
    with concurrent.futures.ProcessPoolExecutor(int(sys.argv[2]),max_tasks_per_child=1) as pool:
        list(pool.map(offer,[(lab,p,k) for p in sources for k in jobs(p)]))
