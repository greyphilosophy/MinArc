"""Benchmark local nonlinear hidden layers with seven trailing-window policies."""
import json
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .hidden import HERE, s, build, measure, replay, capture


def descriptor(bins,mask):
    return struct.pack('<B3H',mask,*bins) if mask else b'\0'


def finalists(rows):
    def rank(r):
        return r['total'],r['stream'],r['mask']
    best=min(rows[1:],key=rank)
    multi=min((r for r in rows if r['mask'].bit_count()>1),key=rank)
    return [rows[0],multi]+([best] if best!=multi else [])


def activity(work,cache,data):
    exe=work/'activity'
    subprocess.run(['g++','-O3',HERE/'activity.cpp','-o',exe],check=True)
    out={}
    for name,fit in data.items():
        pixels=name=='pic'
        spec=int.from_bytes(descriptor(fit['bins'],7),'little')
        with (work/'pixels' if pixels else cache/name/'cold').open('rb') as f:
            values=subprocess.check_output([exe,str(spec),'65536' if pixels else '32768'],stdin=f)
        helped,hurt,changes,*counts=map(int,values.split())
        s.check(sum(counts)==(fit['decisions']+63)//64)
        out[name]=dict(helped=helped,hurt=hurt,changes=changes,frames_by_active_pairs=counts)
    (work/'activity.json').write_text(json.dumps(out,indent=2)+'\n')


def run(root,cache,cal,work,pixels=None):
    files=s.corpus(cal)
    work.mkdir()
    w=work/'model'
    with ThreadPoolExecutor(6) as pool:
        if pixels is None:
            task=pool.submit(capture,root,work,files['pic'])
        else:
            (work/'pixels').write_bytes(pixels.read_bytes())
        build(root,w,'local.h')
        jobs={s.FILES[i]:pool.submit(measure,w,cache,files,i,descriptor) for i in (0,11)}
        if pixels is None:
            task.result()
        jobs['pic']=pool.submit(measure,w,cache,files,13,descriptor)
        data={}
        checks=[]
        for n,job in jobs.items():
            data[n]=job.result()
            for r in finalists(data[n]['rows']):
                checks.append(pool.submit(replay,w,files,n,r))
        for job in checks:
            job.result()
    activity(work,cache,data)
    (work/'local.json').write_text(json.dumps(data,indent=2)+'\n')
    from .local_audit import certify
    (work/'LocalPrices.lean').write_text(certify(data))


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
