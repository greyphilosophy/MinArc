"""Rebuild and verify the bounded Calgary portfolio on Linux x86-64."""
import hashlib, json, os, resource, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calgary_outcomes import table
import minarc

from optimization.portfolio import sha, run, recode, images, replay, check_lean, records
def inputs(src):
    items = sorted((p.name,p.read_bytes()) for p in src.iterdir() if p.is_file())
    manifest = (ROOT/'research/calgary.sha256').read_text().splitlines()
    if [sha(b)+'  '+n for n,b in items] != sorted(manifest,key=lambda s:s.split()[1]):
        raise ValueError('expected all Calgary files')
    return items

def native(w,raw,items):
    exe=w/'outcomes'
    build=run(w,'build',['g++','-std=c++17','-O3','-fopenmp','-s',ROOT/'core/outcome/main.cpp','-lz','-o',exe])
    names=['ocm','adaptive','switch','recursive','derived']
    fit=run(w,'fit',[exe,'encode','raw',*names])
    rows=[]
    for name in names[::-1]:
        data=(w/name).read_bytes()
        check=run(w,'decode-'+name,[exe,'decode',name],raw)
        frame=minarc.FRAME.pack(len(raw),len(data),hashlib.sha256(data).digest())
        magic={'recursive':b'MNAA','derived':b'MNAA','switch':b'MNA5'}.get(name,b'MNA4')
        folder=table(items)
        blob=folder+minarc.HEADER.pack(magic,len(raw),8<<20,hashlib.sha256(raw).digest())+frame+data
        (w/(name+'.mfd')).write_bytes(blob)
        rows.append(dict(name=name,packet=len(data),archive=len(blob),folder=len(folder),frame=len(frame),header=minarc.HEADER.size,sha256=sha(blob),decode=check))
        (w/'native.json').write_text(json.dumps(dict(build=build,fit=fit,reader=exe.stat().st_size,rows=rows),indent=2))
if __name__=='__main__':
    items=inputs(Path(sys.argv[1]))
    raw=b''.join(b for _,b in items)
    w=Path(sys.argv[2]).resolve()
    w.mkdir()
    (w/'raw').write_bytes(raw)
    native(w,raw,items)
    recode(w,len(raw))
    rows=images(w,raw)
    rows.extend(records(w,raw,[len(b) for _,b in items],minarc.outcomes))
    print(replay(w,raw,rows))
    check_lean(rows)
