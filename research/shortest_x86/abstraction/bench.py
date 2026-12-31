"""Full private experiment. Only pinned seeds and local builds are run."""
import hashlib
import json
from pathlib import Path
import subprocess
from ..admission.models import render
from ..champions.native import verify_pinned
from ..quant.fixed_reader import build, encode, r
from ..recipe_proof.search import INNER, SEED
from .proof import WIN, WIN_SHA, TRACE, bands, check, parse, audit

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def measure(folder, seed, trace, winner):
    start = r.clock()
    folder.mkdir()
    check(digest(seed.read_bytes()) == SEED and digest(trace.read_bytes()) == TRACE)
    raw = winner.read_bytes()
    check(digest(raw) == WIN_SHA and len(raw) == WIN)
    inner = r.handoff(raw)
    check(digest(inner) == INNER and inner == r.handoff(seed.read_bytes()))
    teacher = dict(sha=SEED, main=493661, name="fifo")
    scanner = folder/"scan"
    report = dict(winner=WIN_SHA,trace=TRACE,inner=INNER,readers=[])

    def call(*args):
        with trace.open("rb") as inp:
            return subprocess.check_output([scanner,*map(str,args)],cwd=folder,stdin=inp,text=True)

    todo = [0]
    while todo:
        tap = todo.pop(0)
        tick = r.clock()
        work = folder/str(tap)
        info,link,main = build(work,seed,teacher,render=render,tap=tap)
        check(inner[-22826-len(main):-22826] == main)
        if tap == 0:
            subprocess.run(["g++","-std=c++17","-O3","-I",work,HERE/"scan.cpp","-o",scanner],
                           check=True)
        rows = parse(call(tap))
        price = info["packed"]+info["fixed"]+info["header"]
        cuts = bands(rows, price, WIN)
        # Unresolved cells stop the certificate rather than silently disappearing.
        check(cuts is not None)
        samples = []
        for grid,n,sparse in [(1,1,True),(16,131072,False)]:
            call(tap,grid,n,int(sparse))
            weights = [v-8 for v in (folder/"weights").read_bytes()]
            payload = (folder/"stream").read_bytes()
            check(len(weights)==n)
            if sparse:
                check(payload == main and weights == [0])
            table = len(encode(weights,grid,not sparse,len(payload)))-info["header"]
            elf = link(weights,grid,not sparse,payload)
            check(len(elf)==price+table+len(payload))
            samples.append(dict(grid=grid,n=n,sparse=sparse,main=len(payload),weights=table,
                                total=len(elf),sha=digest(elf)))
        report["readers"].append(dict(tap=tap,reader=info,rows=rows,samples=samples,
                                      bands=cuts,cost=r.elapsed(tick)))
        if tap == 0:
            # Only synthesize new refinements after the inherited key is closed.
            gains = [list(map(int,line.split())) for line in call("sample").splitlines()]
            check([i for i,_ in gains]==list(range(1,9)))
            report["gains"]=gains
            todo.extend(i for i,_ in sorted(gains,key=lambda x:-x[1]))
        report["cost"]=r.elapsed(start)
        (folder/"ledger.json").write_text(json.dumps(report,indent=1)+"\n")
        print(tap,price,len(cuts),[s["total"] for s in samples],flush=True)
    return report


def run(folder, seed, trace, winner, corpus):
    from ..recipe_proof.search import price
    report = measure(folder,seed,trace,winner)
    prices,_ = price(folder/"prices",seed)
    built = folder/"prices"/"winner.run"
    check(built.read_bytes()==winner.read_bytes())
    verify_pinned(built,corpus,folder/"native.json",WIN,WIN_SHA)
    return audit(report,json.loads((folder/"native.json").read_text()),prices)
