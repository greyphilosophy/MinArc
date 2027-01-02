"""Leave one physical slot out of the sparse 72/64 book1 winner."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import time
from . import dual
from . import discovery as d

HERE = Path(__file__).resolve().parent
BOOK = '9ffa47cd93bccd732f20e0c304203cfbc1b8a91bedac536e2d8f6051003d9951'


def build(data,i,keep_skip=False):
    if i not in range(73):
        raise ValueError('slot')
    flags = ['g++','-std=c++17','-ffp-contract=off','-fno-math-errno',
             '-DSAT_BLOCK=0','-DTRANSFER=0','-DAUX_END=0','-DDIFFER=12',
             '-DRATE64=1','-DMODE=1','-DPARALLEL=64','-DEXPERT_WIDTH=30',
             f'-DLENGTH={len(data)}','-DBANKS=2','-DINITIAL=64','-DSTEER=3.75',
             '-DPHASE_ERRORS=32768','-DGUIDE=8','-DSTOP=1']
    if i<72:
        flags.append(f'-DOMIT_SLOT={i}')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        opts = ['-DFROZEN_LOO'] if i==72 else []
        subprocess.run([*flags,'-O3','-march=native','-DENCODE',*opts,dual.SOURCE,'-o','encode'],
                       cwd=work,check=True)
        start=time.monotonic()
        enc=subprocess.run([work/'encode'],input=data,capture_output=True,check=True)
        elapsed=round(time.monotonic()-start,3)
        values=list(map(float,enc.stderr.split()))
        if len(values)==(293 if i==72 else 5):
            switch=int(values.pop(0))
        else:
            switch=len(data)
        if len(values)!=(292 if i==72 else 4):
            raise ValueError('trace length')
        (work/'payload').write_bytes(enc.stdout)
        images=[]
        for extra in ([[],['-DISOLATED']] if i<72 else [[]]):
            for option in d.OPTIONS:
                subprocess.run([*flags,*extra,'-march=x86-64','-Oz',*option.split(),'-nostdlib','-static',
                                '-no-pie','-fno-pie','-ffreestanding','-fno-stack-protector',
                                '-fno-exceptions','-fno-asynchronous-unwind-tables',
                                '-Wl,--build-id=none,-T,'+str(dual.sfx.BASE/'image.ld'),
                                dual.SOURCE,dual.sfx.BASE/'packet.S','-o','image'],cwd=work,check=True)
                dual.sfx.strip_sections(work/'image')
                images.append((work/'image').read_bytes())
        blob=min(images,key=len)
        prices=list(map(len,images))
        row=dict(plan=[i,72,64,30],sizes=[min(prices[j::3]) for j in range(3)],
                 skip=prices[:3],isolated=prices[3:],stream=len(enc.stdout),
                 ram=struct.unpack_from('<Q',blob,160)[0],switch=switch,loss=values[:4],
                 sha256=dual.sfx.sha(blob),encode=elapsed)
        if i==72:
            row['frozen']=[values[j:j+4] for j in range(4,292,4)]
        if keep_skip:
            return blob,row,min(images[:3],key=len)
        return blob,row


def price(row):
    return min(row['sizes'])


def effects(rows):
    """Positive deltas mean the omission costs more than keeping the slot."""
    base = rows[0]
    answer = []
    for slot,row in enumerate(rows[1:]):
        direct = base['frozen'][slot]
        learned = [v-u for u,v in zip(base['loss'],row['loss'])]
        feedback = [v-u for u,v in zip(direct,learned)]
        ds = row['stream']-base['stream']
        delta = price(row)-price(base)
        answer.append(dict(slot=slot,direct_bits=round(sum(direct),6),
            feedback_bits=round(sum(feedback),6),retrained_bits=round(sum(learned),6),
            feedback_by_quarter=[round(f,6) for f in feedback],
            coding_remainder_bits=round(8*ds-sum(learned),6),
            stream_bytes=ds,reader_bytes=delta-ds,total_bytes=delta,
            switch_shift=row['switch']-base['switch']))
    return answer


def proof(rows):
    if [r['plan'] for r in rows]!=[[i,72,64,30] for i in [72,*range(72)]]:
        raise ValueError('incomplete physical slot grid')
    idx=min(range(len(rows)),key=lambda i:price(rows[i]))
    alt=min(range(1,len(rows)),key=lambda i:price(rows[i]))
    raw = []
    for i,r in enumerate(rows):
        if len(r['skip'])!=3 or len(r['isolated'])!=(3 if i else 0):
            raise ValueError('missing builds')
        prices=r['skip']+r['isolated']
        if [min(prices[j::3]) for j in range(3)]!=r['sizes']:
            raise ValueError('invalid option minima')
        raw.extend(prices)
    if any(type(v)!=int or v<0 for v in raw):
        raise ValueError('invalid price')
    source=(HERE/'Contribution.lean').read_text().removeprefix('import Std')
    text=source+d.certificate(rows,idx,adaptive=True)+f"""
namespace Measured
set_option maxRecDepth 16384
set_option maxHeartbeats 12000000
def allPrices : List Nat := {raw}
theorem fullMinimum : allPrices.length = 435 ∧ {price(rows[idx])} ∈ allPrices ∧
    ∀ price ∈ allPrices, {price(rows[idx])} ≤ price := by decide
theorem coveredOmissions : plans = MinArc.Contribution.grid := by decide
theorem bestOmission : rows[{alt}]?.map Row.price = some {price(rows[alt])} ∧
    ∀ r ∈ rows.tail, {price(rows[alt])} ≤ r.price := by decide
end Measured
"""
    return text.replace('by decide','by decide +kernel')


def verify(data,entry):
    blob,row=entry
    if len(blob)!=price(row) or dual.sfx.sha(blob)!=row['sha256']:
        raise ValueError('image mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        image=Path(tmp)/'reader'
        dual.standalone.write(image,blob)
        return round(dual.replay(image,data),3)


def search(data,jobs=1):
    if dual.sfx.sha(data)!=BOOK:
        raise ValueError('expected Calgary book1')
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(lambda i:build(data,i,True),[72,*range(72)]))
    rows=[r for _,r,_ in entries]
    d.lean(proof(rows))
    idx=min(range(len(rows)),key=lambda i:price(rows[i]))
    alt=min(range(1,len(rows)),key=lambda i:price(rows[i]))
    verified={str(i):verify(data,entries[i][:2]) for i in sorted({0,idx,alt})}
    j=min(range(1,len(rows)),key=lambda i:min(rows[i]['skip']))
    skip=entries[j][2]
    seconds=verify(data,(skip,dict(sizes=rows[j]['skip'],sha256=dual.sfx.sha(skip))))
    return entries[idx][0],dict(input_sha256=BOOK,rows=rows,selected=idx,
        skip_winner=dict(index=j,sha256=dual.sfx.sha(skip),seconds=seconds),
        best_omission=alt,verified_seconds=verified,contributions=effects(rows))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('book1',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    blob,report=search(args.book1.read_bytes(),args.jobs)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(report))
