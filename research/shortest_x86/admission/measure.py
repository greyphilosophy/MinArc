"""Full trace and two packed decoder layouts for a single policy."""
import hashlib
import json
import subprocess
from ..sharing.run import X, clock, elapsed, check, handoff
from ..successors.bench import digest
from ..tempering import audit
from ..tempering.global_fit import configure
from ..tempering.build import link
from ..suffix.screen import compile_model, signals
from .models import render

SEED='d86daf397c9c9d7f13293f610471d3c7c2c146e2ec62de7ae7cfe781da960bb4'


# These inputs contain identical side data. The old main is always discarded.
LENGTHS = {
    SEED: 493661,
    'c778063fd48e59e57c89a3daf4258e14a263fb001a72838577d2abfe371e12aa': 493831,
    '038d1a108946fe6ed9404bb79bf9789b2aad0a8deac9b56decdfd564a27b6f1b': 495559,
}


def run(w,seed,path,name):
    start=clock()
    w.mkdir()
    signals(path)
    blob = seed.read_bytes()
    old_main = LENGTHS[hashlib.sha256(blob).hexdigest()]
    packet = handoff(blob)[-(42267 + old_main + 22826):]
    check(hashlib.sha256(packet[:42267] + packet[-22826:]).hexdigest() ==
          'cd7a977de326a1935f97f38db0e03bd8baf1932109cfdb93eab0da5e7210581c')
    header=configure(w,audit.read('descent')['winner'],audit.read('pool')['params'],64)
    (w/'composition.h').write_text(header)
    (w/'side').write_bytes(packet[-22826:-18253])
    subprocess.run(['g++','-O3','-I',w,X/'precision/trace.cpp','-o',w/'encode'],check=True)
    src=compile_model(w,name,render)
    with (w/'forecast').open('wb') as out:
        subprocess.run([w/'probe',path,'18022496'],stdout=out,check=True)
    with (w/'forecast').open('rb') as f:
        groups=json.loads(subprocess.check_output([w/'encode','0','8'],cwd=w,stdin=f))
    rows=[]
    for col in (True,False):
        elf,row=link(w,packet,col,src,old_main=old_main)
        if name=='fifo' and col:
            check(row['sha']==SEED)
        (w/f'{int(col)}.run').write_bytes(elf)
        rows.append(row)
        print(name,row,flush=True)
    data=dict(name=name,rows=rows,groups=groups,forecast=digest(w/'forecast'),cost=elapsed(start))
    (w/'result.json').write_text(json.dumps(data,indent=2)+'\n')
    return data
