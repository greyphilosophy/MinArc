"""Rebuild on private inputs, then optionally run the exact pinned ELF."""
import json
from ..champions.native import verify_pinned
from ..suffix import bench
from ..tempering.build import r
from .model import generate
from . import audit, repack
from .audit import ledger


def run(w,seed,cal,path,mode):
    return rebuild(w, seed, cal, path, mode, audit.verify(), audit.read('grid'))


def rebuild(w, seed, cal, path, mode, best, grid, render=generate):
    start = r.clock()
    w.mkdir()
    for name in (grid if mode=='bench' else [best['name']]):
        source = w/name
        bench.run(source,seed,cal,path,[name],render)
        expected = grid[name]
        result = json.loads((source/'results.json').read_text())
        for a,b in zip(result['rows'],expected['forecast']['rows'],strict=True):
            r.check(all(a[k]==b[k] for k in ('forecast','sha','main','packed','total')))
        check = repack.run(w/(name+'-keys'),source,name,render)
        r.check(check['rows']==expected['repack']['rows'])
    data = (w/(best['name']+'-keys')/'winner.run').read_bytes()
    r.check(r.sha256(data).hexdigest()==best['sha'])
    exe = w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode=='native':
        verify_pinned(exe,cal,w/'native.json',best['total'],best['sha'])
    return dict(winner=best,cost=r.elapsed(start))
