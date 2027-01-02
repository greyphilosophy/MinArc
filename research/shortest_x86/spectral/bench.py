"""Exhaustive spectral output-layer synthesis on cold Calgary forecasts."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from ..split import bench as s
from .trace import capture
from .spectrum import project

HERE = Path(__file__).resolve().parent


def edit(src, old, new):
    s.check(src.count(old)==1)
    return src.replace(old,new)


def build(root, w):
    src = root/'single_keep-keys'
    s.setup(w,src)
    modes = (HERE/'modes.h').read_text()
    code = s.variant((src/'decoder.cpp').read_text(),False)
    code = edit(code,'cursor=11+side;', 'cursor=11+side; spectral::mask=packet[cursor++];')
    code = edit(code,'216,bbStart);','216,bbStart+1);')
    code = edit(code,'post.forecast(pr)*2','spectral::forecast(post.forecast(pr),32768)*2')
    code = edit(code,'post.learn(y);pru();','spectral::learn(y);post.learn(y);pru();')
    raster = (s.X/'dequant/stream/src/raster.h').read_text()
    raster = edit(raster,'65536-p))>>16','65536-spectral::forecast(p,65536)))>>16')
    raster = edit(raster,'if(bit)low=', 'spectral::learn(bit); if(bit)low=')
    (w/'raster.h').write_text(raster)
    s.image(w,modes+code,bytes(16),extra_flags=s.FLAGS)
    charge = (s.HERE/'charge.cpp').read_text()
    charge = edit(charge,'assert(argc == 2);','assert(argc == 3); spectral::mask=atoi(argv[2]);')
    charge = edit(charge,'static int prefix=8;', '''
        t.p=spectral::forecast(t.p,32768);
        spectral::learn(t.y);
        static int prefix=8;''')
    (w/'charge.cpp').write_text(modes+charge)
    for path in (w/'charge.cpp',HERE/'pixels.cpp'):
        subprocess.run(['g++','-O3','-I',s.HERE,path,'-o',w/path.stem],check=True)


def encode(w, cache, d, i, mask):
    if i==13:
        s.check((w.parent/"pixels").stat().st_size == 513216*8*4)
        with (w.parent/'pixels').open('rb') as f:
            return subprocess.check_output([w/'pixels',str(mask)],stdin=f)
    with (cache/s.FILES[i]/'cold').open('rb') as f:
        subprocess.check_output([w/'charge',str(i),str(mask)],stdin=f,cwd=d)
    return (d/'coded').read_bytes()+bytes(4)


def measure(w, cache, files, i):
    name=s.FILES[i]
    old=cache/name
    payload=(old/'payload').read_bytes()
    header=payload[:11+int.from_bytes(payload[1:3],'little')]
    s.check(header[0]==i)
    rows=[]
    for mask in range(8):
        d=w/f'{name}-{mask}'
        d.mkdir()
        stream=encode(w,cache,d,i,mask)
        if mask:
            elf=s.link(w.parent,w.name,d,header+bytes([mask])+stream)
        else:
            s.check(header+stream==payload)
            elf=(old/'standalone').read_bytes()
            s.check(payload in elf)
        (d/'candidate').write_bytes(elf)
        row=dict(mask=mask, reader=len(elf)-len(header)-bool(mask)-len(stream),
                 header=len(header), selector=int(bool(mask)), stream=len(stream),
                 total=len(elf), sha=hashlib.sha256(elf).hexdigest())
        rows.append(row)
        print(name,mask,len(stream),len(elf),flush=True)
    (w/f'{name}.json').write_text(json.dumps(rows))
    return rows


def replay(w,files,name,row):
    d=w/f"{name}-{row['mask']}"
    elf=(d/'candidate').read_bytes()
    s.check(hashlib.sha256(elf).hexdigest()==row['sha'])
    result,elapsed=s.run(d,elf,'standalone')
    s.check(result==files[name])
    row.update(seconds=elapsed, output=hashlib.sha256(result).hexdigest())
    print(name,row['mask'],'verified',elapsed,flush=True)


def run(root,cache,cal,work):
    files=s.corpus(cal)
    w=work/'model'
    with ThreadPoolExecutor(5) as pool:
        work.mkdir()
        trace=pool.submit(capture,root,work,files['pic'])
        build(root,w)
        tasks={s.FILES[i]:pool.submit(measure,w,cache,files,i) for i in (0,11)}
        trace.result()
        tasks['pic']=pool.submit(measure,w,cache,files,13)
        checks=[]
        data={}
        for name,job in tasks.items():
            rows=data[name]=job.result()
            for row in [rows[0],min(rows[1:],key=lambda r:r['total'])]:
                checks.append(pool.submit(replay,w,files,name,row))
        for job in checks:
            job.result()
    diagnostic={n:project(work/'pixels' if n=='pic' else cache/n/'cold', n=='pic') for n in data}
    (work/'spectrum.json').write_text(json.dumps(diagnostic,indent=2)+'\n')
    from .audit import certify
    (work/'SpectralPrices.lean').write_text(certify(data))
    (work/'results.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
