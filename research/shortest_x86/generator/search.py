"""Synthesize standalone Linux x86-64 programs for an exact predictor."""
import argparse
from array import array
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import resource
import struct
import subprocess
import sys
import tempfile
import time

from ..recursive_contexts.futures import minimize, synthesize
from ..futures.profile import corpus

HERE = Path(__file__).resolve().parent
LINK = HERE.parent/'output_search'
SPACE = tuple(product(range(3),range(3),range(4),(63,4095)))
RULES = ((1,2,2,63),) + tuple(product([1],[0,2],[2,4,5,6,7,8],[63],[2,3,4,5]))
FLAGS = ('-Oz','-Os')


def digest(data):
    return sha256(data).hexdigest()


def pack(model):
    if sys.byteorder != 'little':
        raise ValueError('little endian host required')
    rows,states,banks = (model[k] for k in ('rows','states','banks'))
    nr,ns = len(rows),len(states)
    if not (0 < nr <= ns < 65536 and model['start']==0):
        raise ValueError('expected canonical predictor with 1..65535 states')
    raw = bytearray(struct.pack('<III',ns,nr,0))
    for row in rows:
        dense = [0]*256
        for col,n in row:
            if not (0 <= col < 256 and 0 < n < 1<<24 and not dense[col]):
                raise ValueError('bad count')
            dense[col]=n
        if not any(dense):
            raise ValueError('empty row')
        raw.extend(struct.pack('<256I',*dense))
    for row,bank in states:
        if not (0 <= row < nr and 0 <= bank < len(banks) and
                len(banks[bank])==256 and all(0 <= x < ns for x in banks[bank])):
            raise ValueError('invalid machine')
        raw.extend(struct.pack('<257H',row,*banks[bank]))
    raw.extend(bytes(-len(raw)%4))
    first = banks[states[0][1]]
    ids = [q for a in first for q in banks[states[a][1]]]
    labels = [states[q][0] for q in ids]
    recovered,canonical,groups,_ = minimize(labels)
    if (recovered!=ids or list(map(list,canonical))!=list(map(list,states)) or list(map(list,groups))!=list(map(list,banks))):
        raise ValueError('noncanonical or history-dependent machine')
    return bytes(raw),array('H',labels).tobytes(),array('H',ids).tobytes()


def clock():
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.monotonic(), time.process_time(), u.ru_utime+u.ru_stime


def elapsed(t):
    return dict(zip(('wall','parent_cpu','child_cpu'),(x-y for x,y in zip(clock(),t))))


def call(folder,*cmd,data=None):
    return subprocess.run(cmd,cwd=folder,check=True,input=data,stdout=subprocess.PIPE).stdout


def verify(image, expected):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'machine'
        exe.write_bytes(image)
        exe.chmod(0o700)
        start = clock()
        replay = subprocess.run(['./machine'],cwd=tmp,env={},stdin=subprocess.DEVNULL,
                                capture_output=True,check=True,timeout=30)
        timing = elapsed(start)
        if replay.stderr or replay.stdout!=expected:
            raise ValueError('native predictor mismatch')
        return timing


def build(w,model,packed,plan,flags,classes=b'',archive=None):
    t = clock()
    expected,labels,ids = packed
    args = ['gcc','-std=c11','-Wall','-Werror','-fno-pie',
            f"-DSTATES={len(model['states'])}", f"-DROWS={len(model['rows'])}",
            *[f'-D{k}={v}' for k,v in zip(('FORM','SUPPORT','FEATURES','LIMIT','DEPTH'),plan)]]
    src = HERE/'machine.c'
    if archive is not None:
        expected,packet = archive
        args.append(f'-DLENGTH={len(expected)}')
    else:
        call(w,*args,'-O3','-DHOST','-no-pie',src,'-o','host')
        packet = call(w,'./host',data=expected+(ids if plan[0]==2 else labels)+classes)
    (w/'packet').write_bytes(packet)
    call(w,'as','--64','--defsym',f'SIZE={len(expected)}',LINK/'direct.S','-o','emit.o')
    setup = elapsed(t)
    for flag in flags:
        t = clock()
        call(w,*args,flag,'-ffreestanding','-fno-stack-protector','-c',src,'-o','model.o')
        call(w,'ld','-s','-z','nosectionheader','-T',LINK/'predict.ld',
             'model.o','emit.o','-o','model')
        image = (w/'model').read_bytes()
        if not image.endswith(packet):
            raise ValueError('packet layout')
        native = verify(image,expected)
        row = dict(plan=list(plan),flag=flag,packet=len(packet),overhead=len(image)-len(packet),
                   total=len(image),sha=digest(image),packet_sha=digest(packet),
                   native=native,trial=elapsed(t),setup=setup if flag==flags[0] else None)
        yield row,image


def search(model,out,plans=SPACE,flags=FLAGS):
    t = clock()
    out.mkdir(mode=0o700)
    packed = pack(model)
    best,rows = None,[]
    from .clusters import discover
    depths = {p[4] for p in plans if len(p)>4}
    codes = {}
    if depths:
        depth = max(depths)
        labels = discover(model['rows'],depth)
        for d in depths:
            codes[d] = bytes(x >> (depth-d) for x in labels)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for plan in plans:
            classes = codes[plan[4]] if len(plan)>4 else b''
            for row,image in build(Path(tmp).resolve(),model,packed,plan,flags,classes):
                rows.append(row)
                if best is None or row['total']<best['total']:
                    best=row
                    (out/'generator.run').write_bytes(image)
                    (out/'generator.run').chmod(0o700)
                    print(row['total'],plan,row['flag'],flush=True)
    stats = resource.getrusage(resource.RUSAGE_CHILDREN)
    report = dict(states=len(model['states']),distributions=len(model['rows']),
                  expanded=len(packed[0]),target=digest(packed[0]),rows=rows,
                  winner=best['sha'],minimum=best['total'],cost=elapsed(t),
                  child_peak_KiB=stats.ru_maxrss,parent_peak_KiB=resource.getrusage(0).ru_maxrss,
                  tools=[subprocess.check_output([tool,'--version'],text=True).splitlines()[0]
                         for tool in ('gcc','as','ld')])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def certificate(report,space=SPACE):
    rows = report['rows']
    if [(tuple(r['plan']),r['flag']) for r in rows] != list(product(space,FLAGS)):
        raise ValueError('incomplete search')
    costs = []
    for r in rows:
        a,b = r['packet'],r['overhead']
        if type(a)!=int or type(b)!=int or min(a,b)<=0 or a+b!=r['total']:
            raise ValueError('bad charge')
        costs.append(f'{a}+{b}')
    best = min(rows,key=lambda r:r['total'])
    n = best['total']
    if (n,best['sha'])!=(report['minimum'],report['winner']):
        raise ValueError('wrong winner')
    lines = [', '.join(costs[i:i+6]) for i in range(0,len(costs),6)]
    values = ',\n  '.join(lines)
    return f"""import Std
namespace Generator
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000

-- Packet + all remaining ELF bytes in Cartesian search order.
def prices : List Nat := [
  {values}]

theorem measured : prices.length = {len(rows)} ∧ prices[{rows.index(best)}]? = some {n} ∧
    prices.all (fun p => decide ({n} ≤ p)) = true := by decide

theorem minimum (p : Nat) (h : p ∈ prices) : {n} ≤ p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p h)
end Generator
"""


def publish(report,out,space=SPACE):
    proof = certificate(report,space)
    image = (out/'generator.run').read_bytes()
    if digest(image)!=report['winner'] or len(image)!=report['minimum']:
        raise ValueError('winner mismatch')
    (out/'Prices.lean').write_text(proof)
    fields = ('plan','flag','packet','overhead','total','sha')
    summary = {k:v for k,v in report.items() if k!='rows'}
    ledger = dict(summary,rows=[{k:r[k] for k in fields} for r in report['rows']])
    (out/'calgary.json').write_text(json.dumps(ledger,separators=(',',':'))+'\n')
    return summary


def generate(source,out,shared=False):
    model = (synthesize(corpus(source))[1] if source.is_dir()
             else json.loads(source.read_text()))
    space = RULES if shared else SPACE
    return publish(search(model,out,space),out,space)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,help='predictor.json or Calgary manifest directory')
    parser.add_argument('out',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--relabel',action='store_true')
    mode.add_argument('--shared-rules',action='store_true')
    args = parser.parse_args(argv)
    if args.relabel:
        from .relabel import run
        print(run(args.source,args.out))
        return
    print(generate(args.source,args.out,args.shared_rules))


if __name__=='__main__':
    main()
