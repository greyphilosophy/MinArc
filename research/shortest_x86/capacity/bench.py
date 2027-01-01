"""Private full-trace reforecast, independent arithmetic replay and ELF pricing."""
import json
import subprocess
from pathlib import Path
from ..abstraction.proof import WIN_SHA, TRACE
from ..recipe_proof.search import INNER, masks, digest
from ..suffix.screen import compile_model, signals, r
from ..tempering import audit
from ..tempering.global_fit import configure
from ..champions.native import verify_pinned
from .models import PLANS, render, bracket

HERE = Path(__file__).resolve().parent
GEO, SIDE = 42267, 22826


def forecast(w, name, path):
    w.mkdir()
    t = r.clock()
    compile_model(w,name,render)
    with (w/'forecast').open('wb') as out:
        subprocess.run([w/'probe',path,str(r.N)],stdout=out,check=True)
    (w/'cost.json').write_text(json.dumps(r.elapsed(t)))


def price(w, name, seed):
    t = r.clock()
    raw = seed.read_bytes()
    r.check(digest(raw)==WIN_SHA)
    inner = r.handoff(raw)
    r.check(digest(inner)==INNER)
    packet = inner[-(GEO+493661+SIDE):]
    header = configure(w,audit.read('descent')['winner'],audit.read('pool')['params'],64)
    (w/'composition.h').write_text(header)
    src,trie = render(name)
    r.check((w/'adaptive_expert.h').read_text()==src and (w/'backoff.h').read_text()==trie)
    (w/'side').write_bytes(packet[-SIDE:-18253])
    trace = digest((w/'forecast').read_bytes())
    if name=='base':
        r.check(trace==TRACE)
    results = []
    for path,args in [(HERE/'loss.cpp',[]),(r.X/'precision/trace.cpp',['0','8'])]:
        subprocess.run(['g++','-O3','-I',w,path,'-o',w/'measure'],check=True)
        with (w/'forecast').open('rb') as f:
            results.append(json.loads(subprocess.check_output([w/'measure',*args],cwd=w,stdin=f)))
    main = (w/'main').read_bytes()
    if name=='base':
        r.check(main==packet[GEO:-SIDE])
    payload = packet[:GEO]+main+packet[-SIDE:]
    rows = []
    for columns in (True,False):
        reader = r.decoder(w,len(main),columns)
        for old,new in [('cursor=42581;',f'cursor={GEO};'),
                        ('packet+'+str(42581+len(main)),'packet+'+str(GEO+len(main)))]:
            r.check(reader.count(old)==1)
            reader = reader.replace(old,new)
        image = r.image(w,reader,payload)
        for key,speed in [(0,115),(87,107)]:
            words = masks(key//16)
            blob,packed,digits = r.outer(w,image,payload[4800:],words,speed_pm=speed)
            elf = r.compact(blob,words,digits)
            r.check(len(elf)==len(main)+61369+packed and len(blob)==len(elf)+18)
            r.check(r.handoff(elf)==image)
            if name=='base' and columns and key==87:
                r.check(elf==raw)
            if not rows or len(elf)<min(x['total'] for x in rows):
                (w/'winner.run').write_bytes(elf)
            rows.append(dict(columns=columns,key=key,packed=packed,total=len(elf),sha=digest(elf)))
    record = dict(name=name,plan=PLANS[name],trace=trace,units=results[0],
                  groups=results[1],main=len(main),rows=rows,price=r.elapsed(t),
                  forecast=json.loads((w/'cost.json').read_text()))
    (w/'record.json').write_text(json.dumps(record,indent=2)+'\n')
    print(name,len(main),[x['total'] for x in rows],flush=True)
    return record


def execution_order(order):
    # Price the original bracket before either adaptive midpoint.
    if sorted(order) != sorted(PLANS):
        raise ValueError("invalid capacity permutation")
    return sorted(order, key=lambda n: n in ("lower", "upper"))


def run(folder,seed,corpus,path,*,preflight=False):
    from .screen import screen, refinement
    from .audit import validate, audit as certify
    folder.mkdir()
    signals(path)
    order = list(PLANS)
    if preflight:
        from .preflight import report
        diagnostics = report(corpus)
        from .acquisition import measure, record
        if measure(path) != record():
            raise ValueError("teacher acquisition evidence mismatch")
        order = execution_order(diagnostics["order"])
        diagnostics["execution_order"] = order
        (folder/"preflight.json").write_text(json.dumps(diagnostics,indent=2)+"\n")
    data = dict(screen=screen(folder/'grid',path),full=[])
    data["extra"] = refinement(folder/"grid",path,data["screen"])
    for name in order:
        if name in ("lower","upper"):
            prices = [min(x["total"] for x in d["rows"]) for d in data["full"][:3]]
            r.check(bracket(prices)==[PLANS[n][0] for n in ("lower","upper")])
        work = folder/name
        forecast(work,name,path)
        data["full"].append(price(work,name,seed))
        data["full"].sort(key=lambda d: list(PLANS).index(d["name"]))
        (folder/'partial.json').write_text(json.dumps(data,indent=2)+'\n')
    winner = validate(data)[0]['winner']
    verify_pinned(folder/winner['name']/'winner.run',corpus,folder/'native.json',
                  winner['total'],winner['sha'])
    data["native"] = json.loads((folder/'native.json').read_text())
    (folder/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    return certify(data)
