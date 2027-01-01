"""Private full Calgary replay, including the six-window reference search."""
import json
import subprocess
import shutil
from ..champions.native import verify_pinned
from ..joint_windows.reader import build, digest, r
from ..six_windows import bench as six
from ..six_windows.proof import snapshot, validate
from .formats import FORMATS, fold
from .proof import CONTROL, audit, frontier


def replay_survivors(w,ref,upper,routed,d,masks):
    start=r.clock()
    folder=w/'survivors'
    folder.mkdir()
    shutil.copyfile(ref/'side',folder/'side')
    prices=[]
    for mask in masks:
        if mask==d['mask']:
            prices.append(d['main'])
            continue
        with upper.open('rb') as f:
            out=subprocess.check_output([ref/'search',routed,str(d['index']),str(mask)],
                                        cwd=folder,stdin=f,text=True)
        r.check([list(map(int,line.split())) for line in out.splitlines()]==d['cells'])
        prices.append((folder/'main').stat().st_size)
    return dict(sizes=prices,cost=r.elapsed(start))


def measure(w,seed,upper,routed,*,all_ties=False):
    w.mkdir()
    ref=w/'reference'
    d=six.measure(ref,seed,upper,routed)
    start=r.clock()
    validate(d)
    old=snapshot()
    for k in ('floors','tied','bounds','index','mask','reduced','cells','sha','dropped'):
        r.check(d[k]==old[k])
    masks=frontier(d)
    pruning=r.elapsed(start)
    rows=[]
    for fmt in FORMATS:
        t=r.clock()
        folder=w/fmt.name
        folder.mkdir()
        packed,link=build(folder,seed,six=fmt.six,codec=fmt)
        i,m=(d['index'],d['mask']) if fmt.six else fold(*d['dropped'][2:])
        main=(ref/('main' if fmt.six else 'reduced-main')).read_bytes()
        blob=link(i,m,main)
        (folder/'winner.run').write_bytes(blob)
        rows.append(dict(name=fmt.name,index=i,mask=m,packed=packed,total=len(blob),
                         sha=digest(blob),cost=r.elapsed(t)))
    return dict(rows=rows,masks=masks,pruning=pruning,
                replay=replay_survivors(w,ref,upper,routed,d,masks) if all_ties else None,
                reference={k:d[k] for k in ('build','search','replay_link')})


def run(w,seed,upper,routed,cal,control,*,all_ties=False):
    data=measure(w,seed,upper,routed,all_ties=all_ties)
    verify_pinned(control,cal,w/'base.json',569173,CONTROL)
    data['base']=json.loads((w/'base.json').read_text())
    best=min(data['rows'][:3],key=lambda row:row['total'])
    for row in [best,data['rows'][-1]]:
        folder=w/row['name']
        verify_pinned(folder/'winner.run',cal,folder/'native.json',row['total'],row['sha'])
        data[row['name']]=json.loads((folder/'native.json').read_text())
    (w/'results.json').write_text(json.dumps(data,indent=1)+'\n')
    return audit(data)
