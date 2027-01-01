"""Rebuild the 571618 checkpoint and measure precision-conditioned alternatives."""
from pathlib import Path
import json, struct, subprocess as sp, tempfile, shutil, sys
from ..counts.search import (encode_masks,parse_masks,normalize,pack,clock,elapsed,
                             sha,target,write,require,choose)
from ..counts.verify import handoff
HERE=Path(__file__).resolve().parent
X=HERE.parent
REF=X/'rate_synthesis/src'
CTRL='ad03beefedbb661becec0d3d16af58605354877339428773baea361bfd5b2d62'
INNER='7e2ccbf455df3bd763fd88d780fa95091a2518595105903b87614cc1327f57ff'
TRACE='27c5abe94d560253e68dff5ee5fb05c9417c68e643a57085fc272de797ff4da1'
EVENTS='b08b0d967cb7df31f71ab0140ab5755e7aecd02bda3d1c8ed01ec3a9e7db9e1b'

def grid(n,d,k):
    return (2*d*k+n)//(2*n)

def minimum(n,lo,hi):
    if not 0<=lo<=hi<=n or not n: raise ValueError('interval')
    # For d <= n adjacent rounded values can only rise by zero or one.
    return next(d for d in range(max(1,hi-lo),n+1)
                if grid(n,d,hi)-grid(n,d,lo)==hi-lo)

def recover(n,d,lo,hi,q):
    k=lo+q-grid(n,d,lo)
    if not lo<=k<=hi or grid(n,d,k)!=q: raise ValueError('inconsistent')
    return k

def run(w,*cmd,**kw):
    return sp.run(cmd,check=True,cwd=w,stdout=sp.PIPE,**kw).stdout

def prepare(w):
    for name in ['image.ld','packet.S','c','learned.inc']:
        shutil.copy(REF/name,w/name)
    for src,dest,delta in [(X/'rate_synthesis/newer/decoder.cpp','decoder.cpp','template'),
                           (X/'dequant/stream/src/expert.h','adaptive_expert.h','expert')]:
        shutil.copy(src,w/dest)
        run(w,'patch','-s','-F0',dest,HERE/(delta+'.diff'))
    src=(w/'decoder.cpp').read_text()
    (w/'fork.h').write_text(src[src.index('static inline unsigned word('):src.index('class Der{')])
    return src

def image(w,src,payload,fast=False,*, extra_flags=(), gc=False):
    if fast:
        src=src.replace('class Der{','extern "C" const U8 trace[]; unsigned ti;\nclass Der{')
        src=src.replace('post.forecast(pr)','(trace[ti]+trace[ti+1]*256)')
        src=src.replace('post.learn(y);pru();','if(ti>=72089984||trace[ti+2]!=fnu||trace[ti+3]!=y)exit(17);ti+=4;')
        src=src.replace('  for (Z i = 0; i < sizeof output;)', 'if(ti!=72089984||sp!=sizeof bb)exit(18);\n  for (Z i = 0; i < sizeof output;)')
    (w/'decoder.cpp').write_text(src)
    (w/'payload').write_bytes(payload)
    (w/'packet.S').write_text((REF/'packet.S').read_text()+(
        '.section .rodata,"a"\n.global trace\ntrace:\n.incbin "forecast"\n' if fast else ''))
    flags=('-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 '
           '-fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib '
           '-ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables '
           '-fno-exceptions -fno-rtti -fno-pie -no-pie').split()
    flags.extend(extra_flags)
    if fast: flags.append('-O3')
    run(w,'g++','-I',HERE,'-I',X,'-I',X/'dequant/stream/src','-DPOLICY=0',*flags,
        '-c','decoder.cpp','-o','decoder.o')
    run(w,'gcc','-c','packet.S','-o','packet.o')
    run(w,'ld',*(['--gc-sections'] if gc else []),'--build-id=none','-T','image.ld','decoder.o','packet.o','-o','image')
    b=bytearray((w/'image').read_bytes())
    end=sum(struct.unpack_from('<Q',b,i)[0] for i in [128,152])
    b[40:48]=bytes(8)
    b[58:64]=bytes(6)
    require(b[:end].endswith(payload),'payload layout')
    return bytes(b[:end])

def outer(w,inner,tail,masks,limit=None,*,speed_pm=115):
    require(type(speed_pm) is int and 1 <= speed_pm <= 1000, "rate in trillionths")
    n=len(inner)-len(tail)
    require(inner[n:]==tail and tail.endswith(bytes(4)),'fixed tail')
    front=n-4800
    data=normalize(inner[:front])+inner[front:n]
    host=(X/'counts/host.c').read_text().replace('30024',str(n)).replace('25224',str(front))
    if limit is not None:
        require(type(limit) is int and limit > 0, 'packing bound')
        host = f'#define PACK_LIMIT {limit}\n' + host
    (w/'host.c').write_text(host)
    run(w,'gcc','-O3','-mpopcnt','-ffp-contract=off','-I',X/'counts','host.c','-o','host')
    packed=pack(w,data,masks,float(f'{speed_pm}e-12'),32,0)
    digits=encode_masks(masks)
    (w/'digits').write_bytes(digits)
    (w/'payload').write_bytes(packed+tail)
    # The kernel supplies the four trailing zeros. Share a nul-terminated
    # argv[0] with existing bytes and reuse the cleared write count.
    asm=(X/'counts/prefix.S').read_text().replace('lea edi,[rsi-34]','mov edi,esi')
    asm=asm.replace('name: .asciz "m"','').replace('push offset name','push offset packet+ALIAS')
    asm=asm.replace('mov r8d,4096','').replace('push rsp; pop rdx\n#ifndef MOVING',
                     'mov dh,16; push rdx; pop r8\n    push rsp; pop rdx\n#ifndef MOVING')
    (w/'code.S').write_text(asm)
    alias=(packed+tail).index(b'm\0')
    run(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,'+str(X/'dequant/loader.ld'),
        '-DMOVING','-DSMALL',f'-DLENGTH={n}',f'-DFILTER_SIZE={front}',f'-DALIAS={alias}',
        f'-DTAIL_BYTES={len(tail)}',f'-DNDIGITS={len(digits)}',f'-DPACKED={len(packed)}',
        f'-DSPEED={speed_pm}e-12','code.S','-o','emit')
    elf=bytearray((w/'emit').read_bytes())
    end=struct.unpack_from('<Q',elf,96)[0]
    require(elf[:end].endswith(digits+packed+tail),'ELF layout')
    elf[40:48]=bytes(8)
    elf[58:64]=bytes(6)
    struct.pack_into('<Q',elf,96,end-4)
    return bytes(elf[:end-4]),len(packed),len(digits)

def edit(src,mask,n,main,side):
    def sub(a,b):
        nonlocal src
        require(src.count(a)==1,a)
        src=src.replace(a,b)
    sub('packet+539338',f'packet+{42581+main}')
    src=src.replace('4573',str(side))
    if mask:
        src='#include "window.h"\n'+src
    if mask&3:
        guard={1:'fnu<10',2:'fnu>=10',3:'true'}[mask&3]
        sub('class Der{','static Bias windows[2];\nclass Der{')
        sub('U3 b=post.forecast(pr)*2+1,mid=',f'''Bias &win=windows[fnu>=10];
U3 probability=post.forecast(pr);
if({guard}) probability=win.forecast(probability,{n});
U3 b=probability*2+1,mid=''')
        sub('post.learn(y);pru();',f'if({guard})win.update(y);\npost.learn(y);pru();')
    if mask&4:
        sub('mt[2048],mmt[2048]','mt[4096],mmt[4096]')
        sub('for(int j=0;j<2048;j++)mt','Window line{};\n for(int j=0;j<4096;j++)mt')
        sub('int inc=fnu==1?2:5;',f'i+=2048*(line.key({n})==1);\n   int inc=fnu==1?2:5;')
        sub('mmt[i]+=inc,b=10;', 'mmt[i]+=inc,b=10;\n   line.observe(b==10);')
    return src

def bench(base,corpus,cache,out):
    import re
    t=clock()
    out.mkdir(exist_ok=True)
    raw,manifest=target(corpus)
    b=base.read_bytes()
    require(sha(b)==CTRL,'checkpoint')
    inner=handoff(b)
    require(sha(inner)==INNER and b[14236:]+bytes(4)==inner[30024:],'control')
    masks=parse_masks(b[994:1098])
    forecast,events=[(cache/f).read_bytes() for f in ('forecast','events')]
    require(sha(forecast)==TRACE and sha(events)==EVENTS,'cache')
    rows=[dict(mask=0,n=0,lag=0,size=len(b),hash=CTRL,inner=INNER,loader=994,
               digits=104,packed=13138,main=496757,side=4573,geo=37781,pic=18271)]
    best=b
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        src=prepare(w)
        widths=bytes(map(int,re.search(r'widths\[\]=\{([^}]+)',src).group(1).split(',')))
        for f in ('trace','side'):
            run(w,'g++','-O3','-I',w,HERE/(f+'.cpp'),'-o',f+'.exe')
        setup=elapsed(t)
        for mask,n in [(0,0)]+[(m,n) for n in (4,8,16) for m in (1,2,4,7)]:
            start=clock()
            sidehist=json.loads(run(w,'./side.exe',str(n or 8),str(mask&4),input=raw+widths+events))
            trace=json.loads(run(w,'./trace.exe',str(mask),str(n or 8),input=forecast))
            main=(w/'main').read_bytes()
            side=(w/'side').read_bytes()
            if not mask&3: require(main==inner[67805:564562],'main control')
            if not mask&4: require(side==inner[564562:-18275],'side control')
            encode=elapsed(start)
            payload=inner[25224:67805]+main+side+inner[-18275:]
            s=edit(src,mask,n,len(main),len(side))
            a=image(w,s,payload)
            if not mask: require(a==inner,'reference image')
            tail=payload[4800:]
            sizes=[]
            for lag in (0,15):
                branch=clock()
                m=masks.copy()
                if lag: m[0]=32769
                elf,packet,digits=outer(w,a,tail,m)
                if not (mask or lag):
                    require(len(elf)==len(b) and [j for j in range(len(b)) if b[j]!=elf[j]]==[814],
                            'reference loader')
                require(handoff(elf)==a,'unmodified handoff')
                sizes.append(len(elf))
                row=dict(mask=mask,n=n,lag=lag,size=len(elf),hash=sha(elf),inner=sha(a),
                         loader=len(elf)-packet-digits-len(tail)+4,digits=digits,packed=packet,
                         main=len(main),side=len(side),geo=37781,pic=18271,outer_cost=elapsed(branch))
                if not lag: row.update(trace=trace,sidehist=sidehist,encode_check=encode)
                rows.append(row)
                if len(elf)<len(best):
                    best=elf
                    (out/'winner').write_bytes(best)
                    (out/'winner').chmod(0o700)
            rows[-1]['pair_cost']=elapsed(start)
            print(mask,n,len(main),len(side),sizes,flush=True)
            write(out/'prices.json',dict(manifest=manifest,output=sha(raw),setup=setup,
                  rows=rows,total=elapsed(t),winner=choose([r['size'] for r in rows])))
        require(sha(best)==rows[choose([r['size'] for r in rows])]['hash'],'winner')

if __name__=='__main__':
    bench(*[Path(x).resolve() for x in sys.argv[1:]])
