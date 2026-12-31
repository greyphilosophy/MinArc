"""Offline experiment for PR 62. Diagnostic packets are not General archives."""
import hashlib
import itertools
import json
from pathlib import Path
import resource
import sys
import time

from optimization import steiner as s, transforms as tr

ROOT = Path(__file__).resolve().parents[1]


def require(ok):
    if not ok:
        raise ValueError('invalid generated hub or stale benchmark')


def majority(a,b,c):
    # Select a when b and c disagree. Otherwise take their common bit.
    return bytes(x ^ ((x ^ y) & (x ^ z)) for x,y,z in zip(a,b,c,strict=True))


def schedule(n, rows, links, masks, patches=()):
    # Bit n denotes a materialized hub. The wire uses node id 8.
    hub = 1<<n
    actions = [(1<<r[0], 0 if r[1]==s.ROOT else 1<<r[1],r) for r in rows]
    actions += [(1<<r[0],hub,r) for r in links]
    actions += [(hub,m,s.HEADER.pack(s.HUB,m,0)) for m in masks]
    actions += [(hub,r[1],r) for r in patches]
    best = [None]*(hub*2)
    best[0] = (0,())
    for state,row in enumerate(best):
        if row is None:
            continue
        price,order = row
        for i,(target,needs,r) in enumerate(actions):
            if state&target or needs&~state:
                continue
            nxt = state|target
            candidate = (price+len(r),order+(i,))
            if best[nxt] is None or candidate<best[nxt]:
                best[nxt] = candidate
    require(best[-1] is not None)
    # Check Bellman inequalities independently of the order tie break.
    for state,row in enumerate(best):
        if row is not None:
            for target,needs,r in actions:
                if not state&target and needs&state==needs:
                    require(best[state|target][0]<=row[0]+len(r))
    packet = b''.join(actions[i][2] for i in best[-1][1])
    require(len(packet)==best[-1][0])
    return packet


def decode(packet,n):
    # Same terminal records as page mode 3. Only the generated-hub record
    # is experimental. The original page reader requires a stored seed first.
    lengths = s._blocks(n)
    ready = {}
    pos = 0
    while pos<len(packet):
        require(pos+s.HEADER.size<=len(packet))
        i,parent,size = s.HEADER.unpack_from(packet,pos)
        pos += s.HEADER.size
        require(i not in ready and pos+size<=len(packet))
        if i==s.HUB:
            require(parent<1<<len(lengths))
            ids = [j for j in range(len(lengths)) if parent>>j&1]
            require(all(j in ready for j in ids))
            args = [ready[j].ljust(lengths[0],b'\0') for j in ids]
            if not size:
                require(len(args)==3)
                ready[i] = majority(*args)
            else:
                require(1<=len(args)<=2)
                pred = args[0] if len(args)==1 else s._xor(*args)
                ready[i] = s._xor(pred,s.restore(packet[pos:pos+size],lengths[0]))
                pos += size
            continue
        require(i<len(lengths) and size)
        data = packet[pos:pos+size]
        pos += size
        width = lengths[i]
        if parent==s.ROOT:
            ready[i] = s.restore(data,width)
        else:
            require(parent in ready)
            pred = ready[parent][:width].ljust(width,b'\0')
            if data[0]==4:
                ready[i] = s._xor(pred,s.restore(data[1:],width,1))
            else:
                require(size==1 and data[0]<4)
                ready[i] = s.move(pred,data[0])
    require(len(ready)==len(lengths)+1 and s.HUB in ready)
    return b''.join(ready[j] for j in range(len(lengths))),ready[s.HUB]


def analyze(page,entry):
    legacy,tree,_,proposals = entry
    width = s._blocks(len(page))[0]
    blocks = [page[i:i+width] for i in range(0,len(page),width)]
    n = len(blocks)
    roots = [s.record(i,s.ROOT,s.edge(b)) for i,b in enumerate(blocks)]
    rows = roots + [s.link(i,j,p,b) for i,b in enumerate(blocks)
                    for j,p in enumerate(blocks) if i!=j]
    menu = [s.Action(1<<r[0],0 if r[1]==255 else 1<<r[1],len(r)) for r in rows]
    base = s.arborescence(n,menu)
    require(base.cost==tree)
    padded = [b.ljust(width,b'\0') for b in blocks]
    for h,(seed,discount,price,_) in zip(s.hubs(blocks,base),proposals,strict=True):
        if price>=tree+seed:
            continue
        require(seed==4+len(s.edge(h)))
        links = [s.link(i,s.HUB,h,b) for i,b in enumerate(blocks)]
        free = s.bounded(n,menu+[s.Action(1<<r[0],0,len(r)) for r in links]).cost
        require(free==price-seed and free>=tree-discount)
        masks = [sum(1<<i for i in ids) for ids in itertools.combinations(range(n),3)
                 if majority(*(padded[i] for i in ids))==h]
        # Check simpler routes using existing operations on the same blocks.
        direct = sum(s.meet(b,h) is not None for b in padded)
        xor = sum(s._xor(a,b)==h for a,b in itertools.combinations(padded,2))
        unary = sum(tr.step(b,op)==h for b in padded for op in tr.OPS)
        packet = schedule(n,rows,links,masks)
        restored,generated = decode(packet,len(page))
        require(restored==page and generated==h and free+4<=len(packet)<=tree+4)
        pos = uses = 0
        while pos<len(packet):
            i,parent,size = s.HEADER.unpack_from(packet,pos)
            if i==s.HUB:
                mask = parent
            elif parent==s.HUB:
                uses += 1
            pos += 4+size
        patches = []
        for count in (1,2):
            for ids in itertools.combinations(range(n),count):
                pred = padded[ids[0]] if count==1 else s._xor(*(padded[j] for j in ids))
                patches.append(s.record(s.HUB,sum(1<<j for j in ids),s.edge(s._xor(pred,h))))
        early = schedule(n,rows,links,[],patches)
        require(decode(early,len(page))==(page,h))
        min_patch = min(map(len,patches))
        require(free+min_patch<=len(early))
        yield dict(min_patch=min_patch,early=len(early),early_saving=tree-len(early),sha256=hashlib.sha256(h).hexdigest(),legacy=legacy,tree=tree,
                   seed=seed,free=free,masks=masks,chosen=mask,uses=uses,
                   direct=direct,xor=xor,unary=unary,charged=len(packet),
                   saving=tree-len(packet),margin_vs_legacy=free-legacy)


def run(folder):
    start = time.perf_counter()
    ledger = json.loads((ROOT/'evidence/steiner.json').read_text())
    cases = []
    for row in ledger['results']:
        raw = (folder/row['source']).read_bytes()
        require(hashlib.sha256(raw).hexdigest()==row['raw_sha256'])
        for i,entry in enumerate(row['price_table']):
            if any(price<entry[1]+seed for seed,_,price,_ in entry[3]):
                for trial in analyze(raw[i*65536:(i+1)*65536],entry):
                    cases.append(dict(source=row['source'],page=i,**trial))
    require(len(cases)==18)
    return dict(cases=cases,cpu_s=time.process_time(),wall_s=time.perf_counter()-start,
                peak_kib=resource.getrusage(0).ru_maxrss)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
