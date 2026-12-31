"""Full trace replay, ELF pricing and optional isolated verification."""
import hashlib
import json
import subprocess as sp
from ..sharing.run import X, handoff, clock, elapsed, check
from ..tempering import audit
from ..tempering.global_fit import configure
from ..tempering.build import link
from ..suffix.screen import signals
from .models import PLANS, render
from .capture import capture

SEED = 'c778063fd48e59e57c89a3daf4258e14a263fb001a72838577d2abfe371e12aa'
CONTROL = '451f20fd27cb94895a533fff75429fdc78d1274062dbf294fc32ad651dd626af'
FEATURES = "a295ce9866903eddb574e71a94ea8b1fc97d4648dad96fab48842190a8bd1a79"
LEVELS = '40ffd7a6b5661ca3a4c991de1c5c0b1e30164e93695263785a96af4bda6ada8d'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def run(w, seed, path, levels=None):
    start = clock()
    check(digest(seed)==SEED)
    if levels is not None:
        signals(path)
    else:
        w.mkdir()
        capture(w,path)
        levels = w/'levels'
    check(digest(levels)==LEVELS)
    check(digest(w/'control')==CONTROL)
    check(digest(w/"features")==FEATURES)
    header = configure(w,audit.read('descent')['winner'],audit.read('pool')['params'],64)
    (w/'composition.h').write_text(header)
    packet = handoff(seed.read_bytes())[-(42267+493831+22826):]
    (w/'side').write_bytes(packet[-22826:-18253])
    sp.run(['g++','-O3','-I',w,X/'precision/trace.cpp','-o',w/'encode'],check=True)
    rows = []
    report = dict(features=digest(w/'features'),setup=elapsed(start),rows=rows)
    for name in PLANS:
        t = clock()
        src,trie = render(name)
        (w/'backoff.h').write_text(trie)
        (w/'adaptive_expert.h').write_text(render(name,True)[0])
        sp.run(['g++','-O3','-ffp-contract=off','-I',w,X/'sharing/measure.cpp','-o',w/'measure'],check=True)
        with (w/'forecast').open('wb') as out:
            sp.run([w/'measure',path,levels,'18022496'],stdout=out,cwd=w,check=True)
        forecast = digest(w/'forecast')
        if name=='large':
            check(forecast==CONTROL)
        with (w/'forecast').open('rb') as f:
            groups = json.loads(sp.check_output([w/'encode','0','8'],stdin=f,cwd=w))
        for col in (True,False):
            elf,row = link(w,packet,col,src,old_main=493831)
            if name=='large' and col:
                check(row['sha']==SEED)
            (w/f'{name}-{int(col)}.run').write_bytes(elf)
            rows.append(dict(row,name=name,forecast=forecast,groups=groups))
            print(name,col,row['main'],row['total'],flush=True)
        rows[-1]['pair_cost']=elapsed(t)
        report['cost']=elapsed(start)
        (w/'ledger.json').write_text(json.dumps(report,indent=2)+'\n')
