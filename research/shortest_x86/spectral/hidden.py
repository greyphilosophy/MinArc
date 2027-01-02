"""Select nonlinear hidden layers from a per-file residual spectrum."""
import hashlib
import json
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .bench import HERE, edit, encode, replay
from .trace import capture
from ..split import bench as s
from .hidden_audit import certify, finalists


def discover(path,scale):
    import numpy as np
    raw=np.fromfile(path,dtype='<u4')
    s.check(len(raw)>0 and (raw>>24).max()<=1 and (raw&65535).max()<scale)
    error=(raw>>24).astype(np.int64)*scale-(raw&65535)
    # Folding is exact at frequencies k/4096. Include the last partial period.
    phase=np.pad(error,(0,(-len(raw))%4096)).reshape(-1,4096).sum(axis=0)
    power=np.abs(np.fft.rfft(phase))**2
    order=sorted(range(1,2048),key=lambda k:(-power[k],k))
    return dict(decisions=len(raw),bins=order[:3],power=[float(power[k]) for k in order[:4]])


def descriptor(bins,mask):
    chosen=[v for i,v in enumerate(bins) if mask>>i&1]
    return struct.pack('<B'+'H'*len(chosen),len(chosen),*chosen)


def build(root,w,source_name="hidden.h"):
    src=root/'single_keep-keys'
    s.setup(w,src)
    modes=(HERE/source_name).read_text()
    if source_name=='amplitude.h':
        modes=edit(modes,'#include "local.h"',(HERE/'local.h').read_text())
    code=s.variant((src/'decoder.cpp').read_text(),False)
    code=edit(code,'cursor=11+side;', 'cursor=11+side; cursor+=spectral::load(packet+cursor); auto rasterStart=packet+cursor;')
    code=edit(code,'216,bbStart);','216,rasterStart);')
    code=edit(code,'post.forecast(pr)*2','spectral::forecast(post.forecast(pr),32768)*2')
    code=edit(code,'post.learn(y);pru();','spectral::learn(y);post.learn(y);pru();')
    raster=(s.X/'dequant/stream/src/raster.h').read_text()
    raster=edit(raster,'65536-p))>>16','65536-spectral::forecast(p,65536)))>>16')
    raster=edit(raster,'if(bit)low=', 'spectral::learn(bit); if(bit)low=')
    (w/'raster.h').write_text(raster)
    s.image(w,modes+code,bytes(16),extra_flags=s.FLAGS)
    load='unsigned char spec[7]={}; unsigned long v=strtoul(argv[argc-1],nullptr,10); for(int j=0;j<7;j++)spec[j]=v>>(8*j); spectral::load(spec);'
    charge=edit((s.HERE/'charge.cpp').read_text(),'assert(argc == 2);','assert(argc == 3);'+load)
    charge=edit(charge,'static int prefix=8;', '''
        t.p=spectral::forecast(t.p,32768);
        spectral::learn(t.y);
        static int prefix=8;''')
    pixels=edit((HERE/'pixels.cpp').read_text(),'#include "modes.h"',modes)
    pixels=edit(pixels,'spectral::mask=atoi(argv[1]);',load)
    for name,source in [('charge',modes+charge),('pixels',pixels)]:
        (w/(name+'.cpp')).write_text(source)
        subprocess.run(['g++','-O3','-I',s.HERE,name+'.cpp','-o',name],cwd=w,check=True)


def measure(w,cache,files,i,describe=descriptor):
    name=s.FILES[i]
    old=cache/name
    payload=(old/'payload').read_bytes()
    header=payload[:11+int.from_bytes(payload[1:3],'little')]
    s.check(header[0]==i)
    fit=discover(w.parent/'pixels' if i==13 else old/'cold',65536 if i==13 else 32768)
    rows=[]
    for mask in range(8):
        d=w/f'{name}-{mask}'
        d.mkdir()
        spec=describe(fit['bins'],mask)
        stream=encode(w,cache,d,i,int.from_bytes(spec,'little'))
        if mask:
            elf=s.link(w.parent,w.name,d,header+spec+stream)
        else:
            s.check(header+stream==payload)
            spec=b''
            elf=(old/'standalone').read_bytes()
            s.check(payload in elf)
        (d/'candidate').write_bytes(elf)
        rows.append(dict(mask=mask,reader=len(elf)-len(header)-len(spec)-len(stream),
                         header=len(header),selector=len(spec),stream=len(stream),
                         total=len(elf),sha=hashlib.sha256(elf).hexdigest()))
    print(name,fit,[r['total'] for r in rows],flush=True)
    fit['rows']=rows
    (w/(name+'.json')).write_text(json.dumps(fit))
    return fit


def run(root,cache,cal,work,pixels=None):
    files=s.corpus(cal)
    work.mkdir()
    w=work/'model'
    with ThreadPoolExecutor(6) as pool:
        if pixels is None:
            task=pool.submit(capture,root,work,files['pic'])
        else:
            (work/'pixels').write_bytes(pixels.read_bytes())
        build(root,w)
        jobs={s.FILES[i]:pool.submit(measure,w,cache,files,i) for i in (0,11)}
        if pixels is None:
            task.result()
        jobs['pic']=pool.submit(measure,w,cache,files,13)
        data={}
        checks=[]
        for n,job in jobs.items():
            data[n]=job.result()
            rows=data[n]['rows']
            for r in finalists(rows):
                checks.append(pool.submit(replay,w,files,n,r))
        for job in checks:
            job.result()
    (work/'hidden.json').write_text(json.dumps(data,indent=2)+'\n')
    (work/'HiddenPrices.lean').write_text(certify(data))


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
