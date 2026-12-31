"""Pack, re-link, and recover each complete executable using the 572716-byte loader."""
import struct
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from ..model import parse_masks,encode_masks,normalize,require
from ..search import clock,elapsed,write,sha,HERE as DEQUANT,OTHER
from ..stream.plan import X, change
from ..stream.build import compile_reader,reader_source
from .screen import INCUMBENT,INNER,read,specialize,plan_for

def loader():
    # Keep the same compact wrapper as the adaptive Calgary checkpoint.
    text=(DEQUANT/'prefix.S').read_text()
    for a,b in [('cmp eax,232','sub eax,232'),('shl eax,8; cmp eax,59392','shl eax,8'),
                ('push rdx\n    push offset name','push rdx\n    push rsp; pop rsi\n    push offset name'),
                ('    lea rsi,[rdx+8]\n',''),('add rsi,rax\n    sub rdx,rax','add esi,eax\n    sub edx,eax'),
                ('    mov eax,[rsi-32]','    movss xmm6,[rsi-16]\n    mov eax,[rsi-32]'),
                ('addss xmm0,[rsi-16]','addss xmm0,xmm6'),
                ('alpha: .float 0.05','alpha: .float 0.11'),
                ('rate: .float SPEED','rate: .float 1.15e-10'),
                ('rates: .float 0.32,2,1.48,1.24','rates: .float 0.6,2,1.25,1.24'),
                ('decay: .float 0.09','decay: .float 0.04')]:
        text=change(text,a,b)
    return text.replace('movss xmm0,[rsi-16]','movaps xmm0,xmm6')

def link(d,digits,packed,tail,front,check=False,*,routed=False):
    require(256<=front<65536 and 32<=len(digits)<=107 and len(tail)>OTHER,'layout')
    code=loader()
    if routed:
        from .route import route_code
        code=route_code(code)
    (d/'prefix.S').write_text(code)
    (d/'digits').write_bytes(digits)
    (d/'payload').write_bytes(packed+tail)
    args=[f'-DLENGTH={front+4800}',f'-DFILTER_SIZE={front}',f'-DTAIL_BYTES={len(tail)}',
          f'-DNDIGITS={len(digits)}',f'-DPACKED={len(packed)}','-DSMALL']
    if check:
        args.append('-DCHECK')
    sp.run(['gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none',
            '-Wl,-T,'+str(DEQUANT/'loader.ld'),*args,'prefix.S','-o','emit'],cwd=d,check=True)
    b=bytearray((d/'emit').read_bytes())
    end=struct.unpack_from('<Q',b,96)[0]
    b[40:48]=bytes(8)
    b[58:64]=bytes(6)
    elf=bytes(b[:end])
    require(elf.endswith(digits+packed+tail),'linked content')
    if check:
        exe=d/'diagnostic'
        exe.write_bytes(elf)
        exe.chmod(0o700)
        return sp.check_output(['./diagnostic'],cwd=d,env={},stdin=sp.DEVNULL)
    require(len(elf)==(991 if routed else 977)+len(digits)+len(packed)+len(tail),'loader bytes')
    return elf

def prepare_reader(out):
    start=clock()
    b=(out/'control').read_bytes()
    require(sha(b)==INCUMBENT,'control SHA')
    d=out/'baseline'
    d.mkdir()
    parts=(d,b[977:1077],b[1077:-558784],b[-558784:],24680)
    require(link(*parts)==b,'relinked control')
    inner=link(*parts,check=True)
    require(sha(inner)==INNER and inner[29480:]==b[-558784:],'inner control')
    (out/'inner').write_bytes(inner)
    result=dict(control=sha(b),inner=sha(inner),time=elapsed(start))
    write(out/'loader.json',result)
    return result

def make_packer(d,n,*,routed=False):
    src=(X/'prefix.c').read_text()
    src=change(src,'static const float rates[]={.32f,2.f,1.48f,1.24f};',
                   'static const float rates[]={.6f,2.f,1.25f,1.24f};')
    src=change(src,'1+.09f*a','1+.04f*a')
    if routed:
        from .route import route_host
        src=route_host(src)
    (d/'prefix.c').write_text(src)
    m=(DEQUANT/'masks.inc').read_text()
    (d/'masks.inc').write_text(change(m,'PREFIX_ALPHA .05f','PREFIX_ALPHA .11f'))
    (d/'host.c').write_text(change((DEQUANT/'host.c').read_text(),'../prefix.c','prefix.c'))
    sp.run(['gcc','-O3','-ffp-contract=off',f'-DLENGTH={n}','host.c','-o','pack'],cwd=d,check=True)

def normalized(inner,front):
    norm=normalize(inner[:front])
    require(normalize(norm,True)==inner[:front],'normalization')
    return norm+inner[front:front+4800]

def pack(packer,masks,data):
    packet=struct.pack('<32QfI',*masks,1.15e-10,0)
    return sp.check_output([packer],input=packet+data)

def assemble(d,inner,front,digits,packed,*,routed=False):
    tail=inner[front+4800:]
    args=d,digits,packed,tail,front
    image=link(*args,routed=routed)
    require(link(*args,check=True,routed=routed)==inner,'inner readback')
    (d/'candidate.run').write_bytes(image)
    return dict(front=front,main=len(tail)-OTHER,packed=len(packed),digits=len(digits),
                total=len(image),inner=sha(inner),sha=sha(image),outer_exact=True)

def build(out,i,fit,picks,reader):
    d=out/f'b{i}'
    d.mkdir()
    src=out/f's{i}'
    row=read(src/'receipt.json')
    stream=(src/'main').read_bytes()
    require(row['id']==i and row['stream']==sha(stream) and len(stream)==row['main'],'stream')
    require(row['plan']==plan_for(i,picks),'policy')
    model=specialize(fit,row['plan'])
    require(sha(model.encode())==row['model'],'model')
    data=(out/'inner').read_bytes()
    require(sha(data)==INNER,'input reader')
    payload=data[24680:24680+42581]+stream+data[-23977:]
    source,table=reader
    inner=compile_reader(d,payload,reader_source(source,len(stream),15,True),model,table)
    front=len(inner)-len(payload)
    make_packer(d,front+4800)
    digits=(out/'control').read_bytes()[977:1077]
    packed=pack(d/'pack',parse_masks(digits),normalized(inner,front))
    result=dict(id=i,stream=row['stream'],**assemble(d,inner,front,digits,packed))
    if i==0:
        require(result['sha']==INCUMBENT and sha(inner)==INNER,'control build')
    write(d/'row.json',result)
    print('ELF',i,result['total'],result['packed'],flush=True)
    return result

def build_grid(out,fit,pilots,reader,jobs,*,overlap=False):
    """The optional wait overlaps compilation with the independent encoding batch."""
    import time
    t=clock()
    def task(i):
        if overlap:
            limit=time.monotonic()+5400
            while not (out/f's{i}'/'receipt.json').is_file():
                if time.monotonic()>=limit:
                    raise TimeoutError(i)
                time.sleep(3)
        return build(out,i,fit,pilots['selected'],reader)
    order=sorted(range(32),key=lambda i:(min(i.bit_count(),2),i!=31,i))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=sorted(pool.map(task,order),key=lambda r:r['id'])
    result=dict(rows=rows,jobs=jobs,time=elapsed(t))
    write(out/'builds.json',result)
    return result
