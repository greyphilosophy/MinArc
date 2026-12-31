"""One controlled ablation. Change the training order and refit as usual."""
import json, sys, time, tempfile, resource, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from optimization import structured, causal, sfx
from minarc import outcomes
from research.structured_bench import corpus
CHAMP="book1 book2 paper1 paper2 news bib trans progc progp progl obj1 obj2 geo pic".split()

def run(folder,target):
    files=corpus(folder)
    data=b''.join(files.values())
    with tempfile.TemporaryDirectory(dir=target.parent) as td:
        work=Path(td).resolve()
        def timeit(fn):
            t=sfx.cpu(),time.monotonic()
            value=fn()
            return value,dict(cpu_s=sfx.cpu()-t[0],wall_s=time.monotonic()-t[1])
        def encode():
            orig=structured.order
            try:
                structured.order=lambda _: [list(files).index(x) for x in CHAMP]
                structured.prepare(work)
                body,plan,tile=structured.arrange(list(files.values()),3,work)
            finally:
                structured.order=orig
            assert len(body)==len(data) and tile is None
            packet=outcomes(body,work,True)[-1]
            return next(causal.variants(work,body,plan,packet,outcomes))
        (name,costs),fit=timeit(encode)
        image=work/'image'
        x,decode=timeit(lambda:subprocess.check_output([image],cwd='/',stdin=subprocess.DEVNULL,env={}))
        if x!=data:raise ValueError("order ablation failed")
        size=image.stat().st_size
        print(json.dumps(dict(order=CHAMP,name=name,**costs,bytes=size,reader=size-costs['payload'],
            sha256=sfx.sha(image.read_bytes()),recovered=sfx.sha(x),build=fit,decode=decode,
            peak_process_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)))
        with target.open('xb') as f:
            f.write(image.read_bytes())

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
