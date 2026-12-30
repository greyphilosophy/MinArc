"""Encode all six laws in one causal pass through the pinned forecast trace."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import subprocess as sp
from .plan import SRC, BASE, SIGNALS, LEVELS, LAWS, keys, change, expert, header, encoders, proposals, more
from ..search import (diagnostic, link, TAIL, INNER, LENGTH, clock, elapsed, target, require,
                      write, sha)
from ..model import parse_masks


def prepare(out,control,cal,cache):
    t=clock()
    out.mkdir()
    raw,manifest=target(cal)
    b=control.read_bytes()
    require(sha(b)==BASE,'checkpoint')
    digits=b[986:1086]
    args=(digits,b[1086:-TAIL],b[-TAIL:],'9e-11',False,None)
    require(link(out,*args)==b,'control recode')
    inner=diagnostic(out,*args)
    require(sha(inner)==INNER and inner[LENGTH:]==b[-TAIL:],'inner digest')
    (out/'inner').write_bytes(inner)
    (out/'control').write_bytes(b)
    for k,h in [('levels',LEVELS),('signals',SIGNALS)]:
        p=(cache/k).resolve(strict=True)
        with p.open('rb') as f:
            require(hashlib.file_digest(f,'sha256').hexdigest()==h,k)
        (out/k).symlink_to(p)
    write(out/'setup.json',dict(target=sha(raw),manifest=manifest,control=BASE,inner=INNER,
                                 signals=SIGNALS,levels=LEVELS,masks=parse_masks(digits),time=elapsed(t)))

def encode(out,idx,key,only=None):
    active=list(range(len(LAWS))) if only is None else [only]
    d=out/str(idx)
    d.mkdir()
    (d/'expert.h').write_text(expert(key) if only is None else header(key,LAWS[only]))
    (d/'arithmetic.h').write_text(encoders())
    (d/'levels').symlink_to(out/'levels')
    (d/'side.bin').write_bytes((out/'inner').read_bytes()[-23977:-18275])
    laws=','.join('{%d,%d,%d}'%LAWS[k] for k in active)
    (d/'bench.cpp').write_text(change((SRC/'bench.cpp').read_text(),'LAWS_HERE',laws))
    flags='-O3 -std=c++17 -ffp-contract=off -DINPUTS=16 -DLAYERS=16 -DRATE=13 -DBANKS=7 -DPPM_DEPTH=12 -DPPM_ESCAPE=1 -DPPM_UPDATE=1 -DCACHED_PPM'
    sp.run(['g++',*flags.split(),'bench.cpp','-o','host'],cwd=d,check=True)
    with (out/'signals').open('rb') as f:
        sp.run(['./host'],stdin=f,cwd=d,check=True)
    # bench.cpp numbers outputs from zero within the active laws.
    receipts=[None]*len(LAWS)
    for local,k in enumerate(active):
        path=d/f'stream{local}'
        if local!=k:
            path=path.rename(d/f'stream{k}')
        b=path.read_bytes()
        if idx==k==0:
            require(b==(out/'inner').read_bytes()[-23977-497061:-23977],'baseline stream')
        receipts[k]=dict(law=LAWS[k],size=len(b),sha=sha(b))
    write(d/'streams.json',dict(key=key,streams=receipts))
    print(idx,key,[receipts[k]['size'] for k in active],flush=True)


def batch(out,keylist,first,jobs,name):
    t=clock()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(lambda t: encode(out,*t),enumerate(keylist,first)))
    write(out/(name+'.json'),dict(first=first,keys=keylist,jobs=jobs,time=elapsed(t)))

def extend(out,jobs):
    t=clock()
    rows=proposals(out)
    write(out/'spectrum.json',dict(rows=rows,time=elapsed(t)))
    batch(out,more(rows),len(keys()),jobs,'second')
