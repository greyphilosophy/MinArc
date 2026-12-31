from pathlib import Path
import tempfile
import struct
import subprocess as sp
from .search import ASM, HERE, clock, elapsed, require, sha, target, write
import sys

def run(cmd,w,src=b''):
    t=clock()
    r=sp.run(cmd,input=src,cwd=w,capture_output=True,env=None,timeout=240)
    if r.returncode: raise RuntimeError((cmd,r.returncode,r.stderr))
    return r.stdout,r.stderr,elapsed(t)

def trial(w,raw,mode,fix):
    flags=['gcc','-Os','-fno-stack-protector','-fno-asynchronous-unwind-tables',
           f'-DMODE={mode}',f'-DFIX={fix}',f'-DN={len(raw)}',HERE/'direct.c']
    _,_,host=run(flags+['-DHOST','-o','encode'],w)
    payload,info,encode=run(['./encode'],w,raw)
    (w/'packet').write_bytes(payload)
    _,_,link=run(flags+['-nostdlib','-static','-no-pie','-Wl,--build-id=none',
                       '-Wl,-T,'+str(ASM/'loader.ld'),'-o','decoder'],w)
    b=bytearray((w/'decoder').read_bytes())
    end=struct.unpack_from('<Q',b,96)[0]
    b[40:48]=bytes(8)
    b[58:64]=bytes(6)
    b=b[:end]
    require(payload in b,'packet')
    (w/'decoder').write_bytes(b)
    (w/'packet').unlink()
    out,_,decode=run(['./decoder'],w)
    require(out==raw,'decode')
    n,e=map(int,info.split())
    return dict(mode=mode,fix=fix,size=len(b),packet=len(payload),reader=len(b)-len(payload),
                hash=sha(b),output=sha(out),blocks=n,corrections=e,host=host,encode=encode,
                link=link,decode=decode)

def bench(corpus,out):
    t=clock()
    raw,manifest=target(corpus)
    rows=[]
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as name:
        for mode,fix in [(m,0) for m in range(6)]+[(5,1),(5,2)]:
            row=trial(Path(name),raw,mode,fix)
            print(mode,fix,row['size'],flush=True)
            rows.append(row)
            write(out/'direct.json',dict(rows=rows,total=elapsed(t),manifest=manifest,
                 cpu=next(l.strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if 'model name' in l),
                 compiler=sp.check_output(['gcc','--version']).decode().splitlines()[0]))

def adaptive(corpus,out):
    t=clock()
    raw,manifest=target(corpus)
    rows=[]
    with tempfile.TemporaryDirectory() as name:
        for mode in (1,5):
            for fix in (3,4):
                row=trial(Path(name),raw,mode,fix)
                print(mode,fix,row['size'],flush=True)
                rows.append(row)
    write(out/'adaptive.json',dict(rows=rows,total=elapsed(t),manifest=manifest))

if __name__=='__main__':
    corpus,out=map(Path,sys.argv[1:])
    bench(corpus,out)
    adaptive(corpus,out)
