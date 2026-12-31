"""Distill sparse byte-history projections into the already-paid mask table."""
from itertools import combinations
from concurrent.futures import ThreadPoolExecutor
from ..model import fwht,parse_masks,encode_masks,require
from ..search import clock,elapsed,sha,write
from .packing import normalized,make_packer,pack,assemble
from .screen import INNER,INCUMBENT,read

def spectrum(data):
    # Joint history/continuation counts followed by a signed transform.
    # Subtract each output bit's marginal to avoid ranking prevalent inputs.
    keys=1<<16
    counts=[0]*keys
    columns=[[0]*keys for _ in range(8)]
    past=0
    for x in data:
        counts[past]+=1
        for j in range(8):
            columns[j][past]+=(x>>j)&1
        past=((past<<8)|x)&65535
    e=[0]*keys
    for col in columns:
        n=sum(col)
        v=fwht([len(data)*a-n*b for a,b in zip(col,counts,strict=True)])
        for i,z in enumerate(v):
            e[i]+=z*z
    # Restrict to encodable cross-byte interactions with different bandwidths.
    result=[]
    for lo,hi in ((2,4),(5,7),(8,12)):
        m=max((m for m in range(256,keys) if m%256 and lo<=m.bit_count()<=hi
               and m%256!=66 and m//256!=66),key=e.__getitem__)
        result.append(dict(mask=m,energy=e[m],band=[lo,hi]))
    return result

def singles(masks,peaks):
    for i,x in enumerate(masks):
        for m in [0]+[p['mask'] for p in peaks]:
            if x!=m:
                yield [[i,m]]

def finalists(rows):
    # Keep the cheapest single in each slot, then try all nonempty subsets
    # of up to three improving edits in different slots.
    ranked=sorted(rows,key=lambda r:(r['total'],r['edits']))
    # Each two-byte projection can add up to two mask bytes. Three
    # simultaneous edits keep NDIGITS+20 in the short displacement range.
    edits={}
    for r in ranked:
        if r['total']>=572716 or len(edits)>=3:
            break
        i,m=r['edits'][0]
        edits.setdefault(i,m)
    pairs=[[i,m] for i,m in sorted(edits.items())]
    return [list(c) for n in range(2,len(pairs)+1) for c in combinations(pairs,n)]

def revise(masks,edits):
    v=list(masks)
    for i,m in edits:
        v[i]=m
    return v

def search(out,jobs):
    start=clock()
    d=out/'projections'
    d.mkdir()
    base=(out/'control').read_bytes()
    inner=(out/'inner').read_bytes()
    require(sha(base)==INCUMBENT and sha(inner)==INNER,'checkpoint')
    masks=parse_masks(base[977:1077])
    data=normalized(inner,24680)
    peaks=spectrum(data)
    make_packer(d,len(data))
    def trial(edits):
        v=revise(masks,edits)
        digits=encode_masks(v)
        # In this range all loader immediates retain their original widths.
        require(32<=len(digits)<=107,'mask range')
        p=pack(d/'pack',v,data)
        return dict(edits=edits,digits=len(digits),packed=len(p),packet=sha(p),
                    total=977+len(digits)+len(p)+558784)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        first=list(pool.map(trial,singles(masks,peaks)))
        print('singles',len(first),min(first,key=lambda r:r['total']),flush=True)
        more=list(pool.map(trial,finalists(first)))
    rows=first+more
    best=min(rows,key=lambda r:r['total'])
    chosen=revise(masks,best['edits'])
    p=pack(d/'pack',chosen,data)
    require(sha(p)==best['packet'],'repack')
    # Only the selected proposal is admitted to the executable portfolio.
    winner=assemble(d,inner,24680,encode_masks(chosen),p)
    require(winner['total']==best['total'],'actual price')
    result=dict(masks=masks,peaks=peaks,rows=rows,chosen=best,winner=winner,
                jobs=jobs,time=elapsed(start))
    write(out/'outer.json',result)
    print('projection',best,winner,result['time'],flush=True)
    return result

def transfer(out,i,edits):
    """Use the same learned mask program on another fully priced variant."""
    src=out/f'b{i}'
    r=read(src/'row.json')
    raw=(src/'inner').read_bytes()
    require(sha(raw)==r['inner'],'input to transfer')
    d=out/f'b{i+32}'
    d.mkdir()
    original=(out/'control').read_bytes()
    masks=revise(parse_masks(original[977:1077]),edits)
    front=r['front']
    packet=pack(src/'pack',masks,normalized(raw,front))
    candidate=assemble(d,raw,front,encode_masks(masks),packet)
    row=dict(id=i+32,stream=r['stream'],**candidate)
    write(d/'row.json',row)
    print('transfer',i,row['total'],flush=True)
    return row

def cross(out,projection,jobs,*,overlap=False):
    import time
    t=clock()
    first=dict(id=32,stream=read(out/'b0'/'row.json')['stream'],**projection['winner'])
    def task(i):
        if overlap:
            limit=time.monotonic()+7200
            while not (out/f'b{i}'/'row.json').is_file():
                if time.monotonic()>=limit:
                    raise TimeoutError(i)
                time.sleep(4)
        return transfer(out,i,projection['chosen']['edits'])
    order=[1,4,5]+[i for i in range(1,32) if i not in (1,4,5)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=[first]+sorted(pool.map(task,order),key=lambda r:r['id'])
    result=dict(rows=rows,jobs=jobs,time=elapsed(t))
    write(out/'cross.json',result)
    return result
