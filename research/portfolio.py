"""Rebuild and verify the bounded Calgary portfolio on Linux x86-64."""
import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calgary_outcomes import table
import minarc

from optimization import sfx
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
    for name in names[2:]:
        data=(w/name).read_bytes()
        check=run(w,'decode-'+name,[exe,'decode',name],raw)
        frame=minarc.FRAME.pack(len(raw),len(data),hashlib.sha256(data).digest())
        magic={'recursive':b'MNAA','derived':b'MNAA','switch':b'MNA5'}.get(name,b'MNA4')
        folder=table(items)
        blob=folder+minarc.HEADER.pack(magic,len(raw),8<<20,hashlib.sha256(raw).digest())+frame+data
        (w/(name+'.mfd')).write_bytes(blob)
        rows.append(dict(name=name,packet=len(data),archive=len(blob),folder=len(folder),frame=len(frame),header=minarc.HEADER.size,sha256=sha(blob),decode=check))
        (w/'native.json').write_text(json.dumps(dict(build=build,fit=fit,reader=exe.stat().st_size,rows=rows),indent=2))


def bench(src, w):
    start = time.monotonic()
    initial = sfx.cpu()
    items = inputs(src)
    raw = b''.join(b for _, b in items)
    w.mkdir()
    (w/'raw').write_bytes(raw)
    native(w, raw, items)
    after_native = sfx.cpu()
    recode(w, len(raw))
    rows = images(w, raw)
    after_flat = sfx.cpu()
    rows.extend(records(w, raw, [len(b) for _,b in items], minarc.outcomes))
    after_records = sfx.cpu()
    winner = replay(w, raw, rows)
    after_replay = sfx.cpu()
    check_lean(rows)
    end = sfx.cpu()
    receipt = dict(
        source_bytes=len(raw), source_sha256=sha(raw),
        files=[dict(name=k, bytes=len(v), sha256=sha(v)) for k,v in items],
        winner=winner['name'], winning_sha256=winner['sha256'],
        winning_bytes=winner['total'], rows=rows,
        native=json.loads((w/'native.json').read_text()),
        cpu_seconds=dict(native=after_native-initial, flat=after_flat-after_native,
                         records=after_records-after_flat, replay=after_replay-after_records,
                         lean=end-after_replay, total=end-initial),
        peak_process_kib=max(resource.getrusage(k).ru_maxrss
                             for k in (resource.RUSAGE_CHILDREN,resource.RUSAGE_SELF)),
        wall=time.monotonic()-start)
    (w/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(winner))


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('usage: portfolio.py CALGARY_DIRECTORY NEW_RESULT_DIRECTORY')
    os.environ.setdefault('OMP_NUM_THREADS','1')
    bench(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
