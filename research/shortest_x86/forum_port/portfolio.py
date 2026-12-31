"""Cross four main forecasts with two raster streams and two reader layouts."""
import json
import shutil
from .models import render
from .raster import raster, spatial, check_pic, r
from .main import build
from ..tempering.build import link
from ..champions.native import verify_pinned

CONTROL = 'c778063fd48e59e57c89a3daf4258e14a263fb001a72838577d2abfe371e12aa'


def save(path, obj):
    path.write_text(json.dumps(obj,indent=2)+'\n')


def cross(root, k, pic):
    start = r.clock()
    w = root/str(k)
    base = json.loads((w/'results.json').read_text())
    rows = base['rows']
    best = min(rows,key=lambda a:a['total'])
    elf = (w/'winner.run').read_bytes()
    r.check(r.sha256(elf).hexdigest()==best['sha'])
    n = best['main']
    packet = r.handoff(elf)[-(42267+n+22826):]
    r.check(packet[42267:-22826]==(w/'main').read_bytes())
    src, trie = render(str(k))
    r.check((w/'adaptive_expert.h').read_text()==src and (w/'backoff.h').read_text()==trie)
    for row in rows:
        row.update(mask=k,raster=18253)
    (w/'raster.h').write_text(spatial())
    for columns in (True,False):
        image,row = link(w,packet,columns,src,old_main=n,raster=pic)
        row.update(mask=k+4,raster=len(pic),forecast=best['forecast'])
        rows.append(row)
        if len(image)<len(elf):
            elf=image
    (w/'selected.run').write_bytes(elf)
    report=dict(rows=rows,base_cost=base['cost'],cross_cost=r.elapsed(start))
    save(w/'cross.json',report)
    return report


def select(rows):
    r.check([(a['mask'],a['columns']) for a in rows] ==
            [(k,c) for k in range(8) for c in (True,False)])
    r.check(rows[0]['sha']==CONTROL and rows[0]['total']==569632)
    for a in rows:
        r.check(a['geo']==42267 and a['total']==43116+a['main']+a['packed']+a['raster'])
        r.check(a['forecast']==rows[2*(a['mask']%4)]['forecast'])
    return min(rows,key=lambda a:a['total'])


def finish(root,cal):
    parts = [json.loads((root/str(k)/'cross.json').read_text()) for k in range(4)]
    rows = sorted([a for p in parts for a in p['rows']],key=lambda a:a['mask'])
    best = select(rows)
    exe = root/'winner.run'
    shutil.copyfile(root/str(best['mask']%4)/'selected.run',exe)
    exe.chmod(0o700)
    save(root/'prices.json',dict(rows=rows,winner=best['sha'],
        costs=[p[c] for p in parts for c in ('base_cost','cross_cost')]))
    verify_pinned(exe,cal,root/'native.json',best['total'],best['sha'])


def run(root,seed,cal,signals):
    root.mkdir()
    for k in range(4):
        build(root,seed,cal,signals,k)
        if not k:
            start = r.clock()
            w = root/'r'
            w.mkdir()
            shutil.copyfile(root/'0/reader',w/'reader')
            original = raster(w,cal,False)
            r.check(original==r.handoff(seed.read_bytes())[-18253:])
            pic = raster(w,cal,True)
            check_pic(w,cal,pic)
            save(root/'raster.json',dict(cost=r.elapsed(start),size=len(pic)))
        cross(root,k,pic)
    finish(root,cal)
