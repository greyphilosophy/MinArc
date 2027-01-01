"""Build the obj2 factorial on private inheritance benchmark outputs."""
import json
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time

from .audit import HERE, CONTROL, PINS, digest, require

PIN = '8a0197cedbb2e383a780fb9ac00951c540b1c8b54795ff2325d996e25b472264'


def source(w, n, plan, custom=None):
    from ..sharing import run as r
    src = r.decoder(w, n, True)
    edits = [('cursor=42581;', 'cursor=42267;'),
             (f'packet+{42581+n}', f'packet+{42267+n}')]
    if plan >= 0:
        header = custom or f'#define PLAN {plan}\n' + (HERE/('readout.h' if plan>=32 else 'expand.h')).read_text()
        edits.extend([
            ('class Der{', header + '\nstatic unsigned objectBits;\nclass Der{'),
            ('U3 b=post.forecast(pr)*2+1,mid=', '''U3 base=post.forecast(pr);
bool enabled=fnu==11 && objectBits++>=8;
if(enabled)base=expansion::forecast(base);
U3 b=base*2+1,mid='''),
            ('post.learn(y);pru();', '''if(enabled)expansion::learn(y,base);
post.learn(y);pru();''')])
    for a,b in edits:
        require(src.count(a)==1,a)
        src=src.replace(a,b)
    return src


def pack(root, w, plan, *, teacher="single_keep", custom=None, control=CONTROL, pin=PIN,
         image_sha="36222659389f07533aa4b2c48e9b3af0e2a5a7f265f8fd5200be089ac7835490"):
    from ..sharing import run as r
    src = root/(teacher+'-keys')
    require(digest(src/'image')==image_sha,'image')
    require(digest(src/'reader')=='40aecb34c4c74f1d51ac114882f45c5b7086d322bbf359b1b1fa6855fec1d7f9','reader')
    for f in ('adaptive_expert.h','backoff.h','reader','composition.h','fork.h','image.ld','learned.inc'):
        shutil.copyfile(src/f,w/f)
    ref=(src/'main').read_bytes()
    require(digest(src/'main')==control,'baseline')
    data=(src/'image').read_bytes()
    at=data.index(ref)
    main=(w/'main').read_bytes()
    payload=data[at-42267:at]+main+data[at+len(ref):at+len(ref)+22826]
    code=source(w,len(main),plan,custom)
    inner=r.image(w,code,payload)
    best=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda x:x['total'])
    words=r.parse_masks(bytes.fromhex(best['digits']))
    for a,b in ((1,4),(20,21)):
        words[a],words[b]=words[b],words[a]
    blob,packed,count=r.outer(w,inner,payload[4800:],words,speed_pm=107)
    elf=r.compact(blob,words,count)
    require(r.handoff(elf)==inner and len(elf)==len(main)+61369+packed,'loader')
    (w/'model.run').write_bytes(elf)
    if plan<0:
        require(digest(w/'model.run')==pin,'champion')
    return dict(plan=plan,main=len(main),packed=packed,total=len(elf),
                sha=digest(w/'model.run'),stream=digest(w/'main'))


def build(root, out, plan):
    require(-1<=plan<45,'plan')
    start=time.monotonic()
    w=out/str(plan)
    w.mkdir(parents=True)
    ref=root/'single_keep'
    for f,pin in PINS.items():
        require(digest(ref/f)==pin,f)
    for f in ('side','fork.h'):
        shutil.copyfile(ref/f,w/f)
    subprocess.run(['g++','-std=c++17','-ffp-contract=off','-O3',f'-DPLAN={plan}',
                    '-I',w,HERE/'expand.cpp','-o',w/'encode'],check=True)
    with (ref/'forecast').open('rb') as trace:
        size,seconds,arrays=subprocess.check_output([w/'encode'],cwd=w,stdin=trace).split()
    row=pack(root,w,plan)
    require(row['main']==int(size),'main')
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    row.update(network_arrays=int(arrays) if plan>=0 else 0, obj_cpu=float(seconds),
               wall=round(time.monotonic()-start,3),child_cpu=round(usage.ru_utime+usage.ru_stime,3),
               peak_kib=usage.ru_maxrss)
    (w/'receipt.json').write_text(json.dumps(row)+'\n')
    print(row,flush=True)


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
