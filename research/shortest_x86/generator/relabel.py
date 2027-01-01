"""Reassign entropy contexts without changing the modeled machine."""
from math import log
import json
from pathlib import Path
import resource
import tempfile
import subprocess

from .clusters import discover
from .search import (HERE, FLAGS, build, call, certificate, clock, corpus, digest,
                     elapsed, pack, synthesize)

PLAN = (1,0,7,63,4)
TRIALS = ((-1,0),) + tuple((penalty,i) for penalty in (0,1,2) for i in range(1,13))
SPACE = tuple(PLAN+t for t in TRIALS)


def assignments(rows):
    initial = discover(rows,4)
    yield initial
    for penalty in (0,1,2):
        labels = bytearray(initial)
        size = [0]*16
        hits = [[0]*256 for _ in size]
        sums = [[0]*256 for _ in size]
        empty = [0.0]*16

        def adjust(i,d):
            k = labels[i]
            size[k] += d
            for x,n in rows[i]:
                hits[k][x] += d
                sums[k][x] += d*n.bit_length()

        def refresh(k):
            n = size[k]
            empty[k] = sum(log((n-h+0.5)/(n+1)) for h in hits[k])

        def score(k,row):
            n = size[k]
            s = empty[k]+log(n+1)
            for x,c in row:
                h = hits[k][x]
                s += log((h+0.5)/(n-h+0.5))
                if penalty:
                    s -= penalty/2*abs(c.bit_length()-(sums[k][x]/h if h else 3))
            return s

        for i in range(len(rows)):
            adjust(i,1)
        for k in range(16):
            refresh(k)
        for _ in range(12):
            for i,row in enumerate(rows):
                k = max(range(16),key=lambda k:score(k,row))
                a = labels[i]
                if k!=a:
                    adjust(i,-1)
                    labels[i] = k
                    adjust(i,1)
                    refresh(a)
                    refresh(k)
            yield bytes(labels)


def residual(w,model,packed,data):
    if len(data)<2:
        raise ValueError('need two literal bytes')
    call(w,'gcc','-O3','-Wall','-Werror','-DHOST','-DLIMIT=63',f'-DLENGTH={len(data)}',
         f"-DSTATES={len(model['states'])}",f"-DROWS={len(model['rows'])}",
         HERE/'machine.c','-o','encode')
    return call(w,'./encode',data=packed[0]+data)


def run(source,out):
    start = clock()
    out.mkdir(mode=0o700)
    data = corpus(source) if source.is_dir() else None
    model = synthesize(data)[1] if data is not None else json.loads(source.read_text())
    packed = pack(model)
    training = elapsed(start)
    kinds = ['generator'] if data is None else ['generator','archive']
    ledgers = {k:dict(rows=[]) for k in kinds}
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        w = Path(tmp).resolve()
        t = clock()
        stream = residual(w,model,packed,data) if data is not None else b''
        encoding = elapsed(t)
        for plan,labels in zip(SPACE,assignments(model['rows']),strict=True):
            if plan==SPACE[0]:
                initial = labels
            for kind in kinds:
                payload = None if kind=='generator' else (data,packet+stream)
                for r,image in build(w,model,packed,PLAN,FLAGS,labels,payload):
                    if kind=='generator':
                        packet = image[-r['packet']:]
                    r.update(plan=list(plan),moved=sum(a!=b for a,b in zip(initial,labels)),
                             assignment=digest(labels))
                    ledger = ledgers[kind]
                    ledger['rows'].append(r)
                    if 'minimum' not in ledger or r['total']<ledger['minimum']:
                        ledger.update(minimum=r['total'],winner=r['sha'])
                        path = out/(kind+'.run')
                        path.write_bytes(image)
                        path.chmod(0o700)
                        if kind=='generator':
                            (out/'new.hex').write_text(packet.hex())
                            if plan==SPACE[0]:
                                (out/'old.hex').write_text(packet.hex())
                        print(kind,r['total'],plan,r['flag'],flush=True)
    stats = dict(target=digest(packed[0]),states=len(model['states']),rows=len(model['rows']),
                 corpus=digest(data) if data is not None else None,bytes=len(data or b''),
                 residual=len(stream),training=training,encoding=encoding,total=elapsed(start),
                 peak_KiB=[resource.getrusage(i).ru_maxrss for i in (0,-1)],
                 tools=[subprocess.check_output([x,'--version'],text=True).splitlines()[0]
                        for x in ('gcc','as','ld')])
    report = dict(stats=stats,**ledgers)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'receipt.json').write_text(json.dumps(evidence(report,out),separators=(',',':'))+'\n')
    return {k:v['minimum'] for k,v in ledgers.items()}


def evidence(report,out):
    """Bind each measurement to a search slot. Keep the packets private."""
    stats = report['stats']
    proof = (HERE/'Relabel.lean').read_text()
    for kind in ('generator','archive'):
        if kind=='archive' and not stats['corpus']:
            continue
        ledger = report[kind]
        prices = certificate(ledger,SPACE)
        image = (out/(kind+'.run')).read_bytes()
        if digest(image)!=ledger['winner'] or len(image)!=ledger['minimum']:
            raise ValueError('winner mismatch')
        if kind=='generator':
            old = bytes.fromhex((out/'old.hex').read_text())
            new = bytes.fromhex((out/'new.hex').read_text())
            if digest(old)!=ledger['rows'][0]['packet_sha'] or not image.endswith(new):
                raise ValueError('packet mismatch')
            if stats['rows']==934 and stats['states']==990:
                proof += f'''
namespace Relabel
def original := unhex (include_str "old.hex")
def selected := unhex (include_str "new.hex")
theorem verified : check original selected = true := by native_decide
theorem lengths : original.size = {len(old)} ∧ selected.size = {len(new)} := by native_decide
'''
                if len(new)<len(old):
                    proof += '''
theorem improvement : ∃ m, feasible decode m original ∧ feasible decode m selected ∧
    ∀ reader, ¬ optimal decode m reader original := by
  apply cheaper original selected verified
  have := lengths
  omega
'''
                proof += 'end Relabel\n'
                (out/'Witness.lean').write_text(proof)
        (out/(kind+'.lean')).write_text(prices)
    return compact(report)


def compact(report):
    fields = ('plan','flag','moved','packet','overhead','total','sha')
    receipt = dict(stats=report['stats'])
    for kind in ('generator','archive'):
        if kind in report:
            ledger = report[kind]
            receipt[kind] = dict(ledger,rows=[{k:r[k] for k in fields} for r in ledger['rows']])
    return receipt
