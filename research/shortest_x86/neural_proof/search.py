"""Full neural retraining with Lean-directed neighbors and physical reader caps."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile

from .models import N, capture, compile_model, decoder, r
from ..tempering import audit
from ..tempering.global_fit import configure
from ..champions.native import verify_pinned
from ..recipe_proof.search import masks, digest
from ..tempering.build import compile_inner

HERE = Path(__file__).resolve().parent
SEED = '3be3af5fc6eaaa64bd358ddc53f10caba3681b7099b3ad666a8b6ff59e0932d3'
LEVELS = '40ffd7a6b5661ca3a4c991de1c5c0b1e30164e93695263785a96af4bda6ada8d'
BASE = 569445
FIXED = 61369


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def lean(extra):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td)/'Proof.lean'
        path.write_text((HERE/'Neural.lean').read_text()+'\nopen Neural\n'+extra)
        return sp.check_output(['lean','-DwarningAsError=true',path],text=True)


def jobs():
    plans = json.loads(lean('#eval jobs\n'))
    r.check(len(plans)==27 and all(sorted(order)==list(range(27)) for _,order in plans))
    return plans


def setup(w, seed):
    blob = seed.read_bytes()
    r.check(digest(blob)==SEED)
    packet = r.handoff(blob)[-(42267+493661+22826):]
    header=configure(w,audit.read("descent")["winner"],audit.read("pool")["params"],64)
    (w/"composition.h").write_text(header)
    (w/'side').write_bytes(packet[-22826:-18253])
    sp.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    return packet


def pack(w, inner, tail, variant, limit):
    words, rate = (masks(5),107) if variant==0 else (masks(0),115)
    try:
        wide,n,count = r.outer(w,inner,tail,words,limit,speed_pm=rate)
    except sp.CalledProcessError as e:
        if not (limit and e.cmd==[w/'host'] and e.returncode==73 and len(e.output)==limit):
            raise
        return None, limit
    elf = r.compact(wide,words,count)
    r.check(len(elf)==len(tail)+1076+n and len(wide)==len(elf)+18)
    r.check(r.handoff(elf)==inner)
    return elf,n


def predict(w, signals, levels, gains):
    a,b,c = gains
    compile_model(w,a,b,'cached',c)
    with (w/'forecast').open('wb') as out:
        sp.run([w/'trial',signals,levels,str(N)],cwd=w,stdout=out,check=True)
    r.check((w/'forecast').stat().st_size==4*N)
    return sha(w/'forecast')


def measure(w,signals,levels,packet,key,gains,winner,layout,total,output,check_seed):
    """Train one mixer and price all eight layouts against a shared budget."""
    t=r.clock()
    forecast=predict(w,signals,levels,gains)
    with (w/'forecast').open('rb') as f:
        groups=json.loads(sp.check_output([w/'trace','0','8'],cwd=w,stdin=f))
    main=(w/'main').stat().st_size
    row=dict(key=key,gains=gains,forecast=forecast,main=main,groups=groups,
             sources=[],layouts=[])
    for inline in (True,False):
        src=decoder(gains,inline)
        row['sources'].append(digest(src.encode()))
        for col in (True,False):
            inner,payload=compile_inner(w,packet,col,src,493661)
            for variant in range(2):
                idx=len(row['layouts'])
                limit=total-FIXED-main
                control=check_seed and key==0 and idx==0
                if limit<=0:
                    elf,n=None,0
                else:
                    elf,n=pack(w,inner,payload[4800:],variant,None if control else limit)
                rec=dict(lower=n,cut=elf is None)
                if elf is not None:
                    rec['sha']=digest(elf)
                    r.check(len(elf)==FIXED+main+n)
                    r.check(rec['sha']==SEED if control else len(elf)<total)
                    total,winner,layout=len(elf),key,idx
                    (w/output).write_bytes(elf)
                row['layouts'].append(rec)
    row['cost']=r.elapsed(t)
    return row,winner,layout,total


def search(w,seed,signals,levels):
    start=r.clock()
    plans=jobs()
    r.check(sha(levels)==LEVELS)
    packet=setup(w,seed)
    proof=predict(w,signals,levels,[16,16,4])
    r.check(proof==sha(w/'direct'))
    report=dict(capture=json.loads((w/'capture.json').read_text()),cache=sha(w/'features'),
                direct=proof,seed=SEED,rows=[])
    todo=set(range(27))
    winner,layout,total=0,0,BASE
    while todo:
        key=next(i for i in plans[winner][1] if i in todo)
        todo.remove(key)
        row,winner,layout,total=measure(w,signals,levels,packet,key,plans[key][0],
                                        winner,layout,total,'winner.run',True)
        report['rows'].append(row)
        report.update(winner=winner,layout=layout,total=total,search=r.elapsed(start))
        (w/'results.json').write_text(json.dumps(report,indent=2)+'\n')
        print(key,gains,main,total,flush=True)
    return report


def run(w,seed,calgary,signals,levels):
    from .audit import audit as verify
    capture_cost=capture(w,signals)
    (w/'capture.json').write_text(json.dumps(capture_cost))
    report=search(w,seed,signals,levels)
    row=next(x for x in report['rows'] if x['key']==report['winner'])
    sha_winner=row['layouts'][report['layout']]['sha']
    verify_pinned(w/'winner.run',calgary,w/'native.json',report['total'],sha_winner)
    return verify(w)
