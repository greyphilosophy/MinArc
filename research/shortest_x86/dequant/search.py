"""Price whole ELF files. Every finalist restores a common, pinned inner ELF."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import resource
import struct
import subprocess as sp
import tempfile
import time

from .tensor import canonical
from .model import (FRONT, LENGTH, PIVOTS, RATES, encode_masks, normalize,
                    parse_masks, propose, rank_one, require)

HERE = Path(__file__).resolve().parent
BASE = 'd54df57ec446c2dd59f9fcd9e530528326b1360ed108ca4544175169a067c36d'
INNER = '320c7b9315e8db240eeab689df8a9eb35afae6c41c530c65caf5a8f5484449f7'
MAIN = 497061
OTHER = 37781 + 5702 + 18275
TAIL = MAIN + OTHER
sha = lambda b: hashlib.sha256(b).hexdigest()


def clock():
    a, b = [resource.getrusage(w) for w in (0, -1)]
    return time.monotonic(), a.ru_utime+b.ru_utime, a.ru_stime+b.ru_stime


def elapsed(start):
    wall, user, system = [round(b-a,6) for a,b in zip(start,clock())]
    return dict(wall=wall, user=user, system=system, cpu=round(user+system,6),
                max_process_KiB=max(resource.getrusage(w).ru_maxrss for w in (0,-1)))


def write(path, data):
    path.write_text(json.dumps(data, indent=2)+'\n')


def target(corpus):
    raw = bytearray()
    parts = []
    for line in (HERE.parent.parent/'calgary.sha256').read_text().splitlines():
        h, name = line.split()
        data = (corpus/name).read_bytes()
        require(sha(data)==h, name)
        parts.append([name, len(data), h])
        raw.extend(data)
    require(len(parts)==14 and len(raw)==3141622, 'manifest')
    return bytes(raw), parts


def link(folder, digits, packed, tail, rate, spectral, pivot, small=True, check=False, *,
         front=FRONT, main=MAIN):
    (folder/'digits').write_bytes(digits)
    (folder/'payload').write_bytes(packed+tail)
    require(256 <= front < 65536 and 0 < main < (1<<30), 'component lengths')
    flags = [f'-DLENGTH={front+4800}', f'-DFILTER_SIZE={front}', f'-DTAIL_BYTES={main+OTHER}',f'-DNDIGITS={len(digits)}',
             f'-DPACKED={len(packed)}',f'-DSPEED={rate}']
    if spectral:
        flags.append('-DWALSH')
    if small:
        flags.append('-DSMALL')
    if check:
        flags.append('-DCHECK')
    if pivot:
        a,k,v = pivot
        flags.extend([f'-DANCHOR={a}', f'-DPIVOT={k}', f'-DVALUE={v}'])
    require(len(tail)==main+OTHER, 'tail')
    sp.run(['gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none',
            '-Wl,-T,'+str(HERE/'loader.ld'), *flags,HERE/'prefix.S','-o','emit'],
           cwd=folder,check=True)
    b = bytearray((folder/'emit').read_bytes())
    end = struct.unpack_from('<Q',b,96)[0]
    require(0 < end <= len(b) and b[end-len(tail)-len(packed)-len(digits):end] ==
            digits+packed+tail, 'link layout')
    b[40:48] = bytes(8)
    b[58:64] = bytes(6)
    return bytes(b[:end])


def diagnostic(folder, *args, **kwargs):
    b = link(folder,*args,**kwargs,check=True)
    path = folder/'restore'
    path.write_bytes(b)
    path.chmod(0o700)
    return sp.check_output(['./restore'],cwd=folder,env={},stdin=sp.DEVNULL)


def capture(folder, base):
    require(sha(base)==BASE,'wrong control executable')
    digits, packed, tail = base[989:1094],base[1094:-TAIL],base[-TAIL:]
    spec = digits, packed, tail, RATES[0], False, None
    require(link(folder,*spec,small=False)==base,'control did not rebuild')
    inner = diagnostic(folder,*spec,small=False)
    require(sha(inner)==INNER and inner[LENGTH:]==tail, 'wrong recovered inner')
    return inner, parse_masks(digits)


def candidates(prefix, old):
    props = propose(prefix)
    # An exact parity of the masked history is a single Walsh character.
    # Keeping the masked bits gives the mixer access to their joint pattern.
    choices = [(old[14],False), (0,False)]
    for row,bond in zip(props,canonical(props),strict=True):
        choices.extend([(row['mask'],False),(bond['mask'],True)])
    return props,choices


def prepare(work, control, corpus):
    start = clock()
    raw,parts = target(corpus)
    base = control.read_bytes()
    inner, masks = capture(work,base)
    norm = normalize(inner[:FRONT])
    require(normalize(norm, True)==inner[:FRONT], 'branch normalization')
    header = inner[FRONT:LENGTH]
    props, features = candidates(norm+header, masks)
    planes = []
    for pivot in PIVOTS:
        residual = rank_one(header, pivot)
        require(rank_one(residual,pivot,True)==header, 'rank inverse')
        tag = (*pivot, header[pivot[0]*25+pivot[1]]) if pivot else None
        planes.append((norm+residual,tag))
    sp.run(['gcc','-O3','-ffp-contract=off','-I',HERE,HERE/'host.c',
            '-o',work/'host'],check=True)
    meta = dict(control=BASE, inner=INNER, manifest=parts, target=sha(raw),
                proposals=props, main=MAIN, other=OTHER, setup=elapsed(start))
    return meta, inner, masks, features, planes


def search(work, control, corpus, jobs):
    start = clock()
    work = work.resolve()
    require(1 <= jobs <= 32, 'invalid job count')
    work.mkdir(exist_ok=False)
    meta,inner,masks,features,planes = prepare(work,control,corpus)
    write(work/'setup.json',meta)
    t = clock()
    def trial(idx):
        plane, f, r = idx
        data, pivot = planes[plane]
        mask, spectral = features[f]
        ms = masks.copy()
        ms[14] = mask
        digits = encode_masks(ms)
        packet = struct.pack('<32QfI',*ms,float(RATES[r]),int(spectral))
        packed = sp.check_output([work/'host'], input=packet+data)
        with tempfile.TemporaryDirectory(dir=work) as td:
            folder = Path(td)
            args = digits, packed, inner[LENGTH:], RATES[r], spectral, pivot
            elf = link(folder,*args)
            require(diagnostic(folder,*args)==inner,'inner mismatch')
            if not any(idx):
                require(link(folder,*args,small=False)==control.read_bytes(),
                        'control encoding mismatch')
            n = len(elf)-len(packed)-TAIL
            row = dict(key=list(idx),mask=mask,parity=spectral,rate=RATES[r],
                       pivot=pivot,digits=len(digits),packed=len(packed),loader=n,
                       total=len(elf),sha=sha(elf),stream=sha(packed))
            require(n>=len(digits)+232, 'reader accounting')
            print(*idx, len(packed),n,len(elf),flush=True)
            return row, elf
    # The samples only generate proposals. Every proposed point is costed.
    keys = [(a,b,c) for a in range(len(planes)) for b in range(len(features))
            for c in range(len(RATES))]
    rows = []
    best = control.read_bytes()
    best_index = None
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i,(row,elf) in enumerate(pool.map(trial,keys)):
            rows.append(row)
            if len(elf)<len(best):
                best,best_index=elf,i
    meta.update(rows=rows, selected=best_index, winner=sha(best), bytes=len(best),
                trials=elapsed(t), jobs=jobs)
    (work/'winner.run').write_bytes(best)
    (work/'winner.run').chmod(0o700)
    meta['total_search'] = elapsed(start)
    write(work/'search.json',meta)
    print(meta['bytes'],best_index,meta['total_search'],flush=True)


def replay(work, corpus):
    t = clock()
    evidence = json.loads((work/'search.json').read_text())
    b = (work/'winner.run').read_bytes()
    require(sha(b)==evidence['winner'] and len(b)==evidence['bytes'],'winner')
    ref, parts = target(corpus)
    require(parts==evidence['manifest'] and sha(ref)==evidence['target'],'target')
    with tempfile.TemporaryDirectory() as name:
        path = Path(name)/'winner'
        path.write_bytes(b)
        path.chmod(0o700)
        begin = clock()
        with sp.Popen(['./winner'],cwd=name,env={},stdin=sp.DEVNULL,stdout=sp.PIPE) as p:
            while True:
                try:
                    out,_ = p.communicate(timeout=120)
                    break
                except sp.TimeoutExpired:
                    stat = Path(f'/proc/{p.pid}/stat')
                    if stat.exists():
                        ticks = sum(map(int,stat.read_text().split(') ')[1].split()[11:13]))
                        print('replay CPU',ticks/os.sysconf('SC_CLK_TCK'),flush=True)
            require(p.returncode==0 and list(Path(name).iterdir())==[path],'native execution')
        run = elapsed(begin)
        require(out==ref, 'Calgary comparison')
        pos=0
        for n,size,h in parts:
            require(sha(out[pos:pos+size])==h,n)
            pos+=size
        require(pos==len(out),'trailing bytes')
    result=dict(winner=sha(b),bytes=len(b),raw_bytes=len(out),output=sha(out),
                files=len(parts),native=run,with_comparison=elapsed(t))
    write(work/'verified.json',result)
    print(result,flush=True)
