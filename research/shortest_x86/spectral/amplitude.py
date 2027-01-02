"""Exact ELF search over causal continuously fitted amplitude policies."""
import json
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .local import descriptor
from .hidden import HERE, s, build, measure, replay, capture


def best(rows):
    return min(rows[1:],key=lambda r:(r['total'],r['stream'],r['mask']))


def histogram(work,cache,data):
    exe=work/'gain'
    subprocess.run(['g++','-O3',HERE/'gain.cpp','-o',exe],check=True)
    out={}
    for name,fit in data.items():
        pixels=name=='pic'
        choice=best(fit['rows'])['mask']
        spec=int.from_bytes(descriptor(fit['bins'],choice),'little')
        with (work/'pixels' if pixels else cache/name/'cold').open('rb') as f:
            values=subprocess.check_output([exe,str(spec),'65536' if pixels else '32768'],stdin=f)
        proposed,changed,*counts=map(int,values.split())
        s.check(sum(counts)==fit['decisions'] and changed<=proposed)
        out[name]=dict(policy=choice,proposed=proposed,changed=changed,counts=counts)
    (work/'gains.json').write_text(json.dumps(out,indent=2)+'\n')


def run(root,cache,cal,work,pixels=None):
    files=s.corpus(cal)
    work.mkdir()
    w=work/'model'
    with ThreadPoolExecutor(6) as pool:
        if pixels is None:
            task=pool.submit(capture,root,work,files['pic'])
        else:
            (work/'pixels').write_bytes(pixels.read_bytes())
        build(root,w,'amplitude.h')
        jobs={s.FILES[i]:pool.submit(measure,w,cache,files,i,descriptor) for i in (0,11)}
        if pixels is None:
            task.result()
        jobs['pic']=pool.submit(measure,w,cache,files,13,descriptor)
        data={}
        checks=[]
        for n,job in jobs.items():
            data[n]=job.result()
            rows=data[n]['rows']
            for r in (rows[0],best(rows)):
                checks.append(pool.submit(replay,w,files,n,r))
        for job in checks:
            job.result()
    histogram(work,cache,data)
    (work/'amplitude.json').write_text(json.dumps(data,indent=2)+'\n')
    from .amplitude_audit import certify
    (work/'AmplitudePrices.lean').write_text(certify(data))


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
