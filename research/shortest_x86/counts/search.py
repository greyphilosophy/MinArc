"""Repack a pinned Calgary witness. Use only trusted local inputs."""
from pathlib import Path
import json, struct, subprocess as sp, tempfile
from ..dequant.search import clock, elapsed, sha, target, write, require
from ..dequant.model import parse_masks, encode_masks, normalize

HERE=Path(__file__).resolve().parent
ASM=HERE.parent/'dequant'
BASE='fc138ee18ab8029e550e33daad0ed94e3516fafa86c00f16be6dc6e098017eaa'
N=30024
F=N-4800
rank_order=sorted(range(256),key=lambda x:(x.bit_count(),x))

def bounds(n,q,d):
    """Round half up, q=round(d*k/n). Empty iff lo>hi."""
    return max(0,-(-(2*q-1)*n//(2*d))),min(n,((2*q+1)*n-1)//(2*d))

def choose(costs):
    return min(range(len(costs)),key=costs.__getitem__)

def build(w,digits,packed,tail,speed,slot=32,diff=0,check=False):
    (w/'digits').write_bytes(digits)
    (w/'payload').write_bytes(packed+tail)
    flags=['-DMOVING','-DSMALL',f'-DLENGTH={N}',f'-DFILTER_SIZE={F}',
           f'-DTAIL_BYTES={len(tail)}',f'-DNDIGITS={len(digits)}',
           f'-DPACKED={len(packed)}',f'-DSPEED={speed}']
    if slot<32: flags.append(f'-DSLOT={slot}')
    if diff: flags.append('-DDIFFERENCE')
    if check: flags.append('-DCHECK')
    sp.run(['gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none',
            '-Wl,-T,'+str(ASM/'loader.ld'),*flags,HERE/'prefix.S','-o','emit'],cwd=w,check=True)
    b=bytearray((w/'emit').read_bytes())
    end=struct.unpack_from('<Q',b,96)[0]
    b[40:48]=bytes(8)
    b[58:64]=bytes(6)
    require(b[:end].endswith(digits+packed+tail),'layout')
    return bytes(b[:end])

def restore(w,*spec):
    p=w/'check'
    p.write_bytes(build(w,*spec,check=True))
    p.chmod(0o700)
    return sp.check_output([p],cwd=w,env={},stdin=sp.DEVNULL)

def init(w,base):
    require(sha(base)==BASE,'incumbent hash')
    digits,packed,tail=base[998:1102],base[1102:14229],base[14229:]
    spec=digits,packed,tail,1.15e-10
    b=build(w,*spec)
    require(b==base, 'rebuild '+str((len(b),next((i for i,(x,y) in enumerate(zip(b,base)) if x!=y),None))))
    inner=restore(w,*spec)
    require(len(inner)==N+len(tail) and inner[N:]==tail,'inner')
    data=normalize(inner[:F])+inner[F:N]
    sp.run(['gcc','-O3','-mpopcnt','-ffp-contract=off','-I',HERE,HERE/'host.c','-o',w/'host'],check=True)
    return inner,data,parse_masks(digits),tail

def pack(w,data,masks,rate,slot,diff):
    params=struct.pack('<32QfII',*masks,rate,slot,diff)
    return sp.check_output([w/'host'],input=params+data)

def menu(masks):
    yield 'control',masks,32,0
    for k in range(32):
        for mask,mode in [(255,'count8'),(65535,'count16'),(0xff00,'delta8'),
                          (257,'endpoints8'),(17,'endpoints4'),(0,'drop')]:
            if mode=='drop' and not masks[k]: continue
            m=masks.copy()
            m[k]=mask
            yield f'{mode}.{k}',m,k if mode.startswith(('count','delta')) else 32,int(mode=='delta8')

def measure(w,inner,data,tail,name,m,k,d,rate):
    start=clock()
    packet=pack(w,data,m,rate,k,d)
    spec=encode_masks(m),packet,tail,rate,k,d
    elf=build(w,*spec)
    require(restore(w,*spec)==inner,'inner '+name)
    row=dict(name=name,size=len(elf),packet=len(packet),digits=len(spec[0]),
             reader=len(elf)-len(packet)-len(spec[0])-len(tail),
             hash=sha(elf),cost=elapsed(start))
    return elf,row

def search(base,corpus,out):
    start=clock()
    raw,manifest=target(corpus)
    b=base.read_bytes()
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        inner,data,masks,tail=init(w,b)
        setup=elapsed(start)
        rows=[]
        best=b
        for name,m,k,d in menu(masks):
            elf,row=measure(w,inner,data,tail,name,m,k,d,1.15e-10)
            require(rows or elf==b,'host rebuild')
            rows.append(row)
            if len(elf)<len(best):
                best=elf
                print(name,len(best),flush=True)
            if len(rows)%10==0: print(len(rows),flush=True)
        winner=choose([r['size'] for r in rows])
        require(rows[winner]['hash']==sha(best),'minimum')
        (out/'winner').write_bytes(best)
        (out/'winner').chmod(0o700)
        write(out/'prefix.json',dict(setup=setup,manifest=manifest,output=sha(raw),
              inner=sha(inner),tail=len(tail),rows=rows,winner=winner,total=elapsed(start)))

if __name__=='__main__':
    import sys
    search(*map(Path,sys.argv[1:]))
