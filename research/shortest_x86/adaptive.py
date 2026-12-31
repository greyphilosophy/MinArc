"""Reuse trained-on-decode statistics in the MinArc Calgary specialist."""
import json,struct,subprocess
from pathlib import Path
import boot,carry
from boot import HERE,r

INNER='a42726c6e7a0d44ad273ce086f817af142b54bf52c767cd6371b883fda6d96ee'
BASE=(.014,.05,9e-11,.32,2.,1.48,1.24,.09)
OPTIONS=((1,[.08,.1,.12,.15]),(2,[8e-11,1e-10,1.15e-10]),
         (7,[.04,.06,.12,.16]),(3,[.16,.24,.45]),(4,[1.5,1.8,2.3]),
         (5,[1.,1.25,1.75]),(6,[.9,1.1,1.5]),(0,[.01,.012,.016,.018]))

def asm(params,tail):
    code=r.once((HERE/'partition_loader.S').read_text(),'mov edx,558819',f'mov edx,{tail}')
    for label,v in zip(['prior','alpha','rate','rates','decay'],
                       [*params[:3],','.join(map(str,params[3:7])),params[7]]):
        key=label+': .float '
        old=next(s for s in code.splitlines() if s.startswith(key))
        code=r.once(code,old,key+str(v))
    return code

def host(w,size):
    tool=r.s.backend().tool
    src=(HERE/'prefix.c').read_text()
    src=r.once(src,'static const float rates[]={.32f,2.f,1.48f,1.24f};','const float *rates=knobs+3;')
    src=r.once(src,'1+.09f*a','1+knobs[7]*a')
    (w/'prefix.c').write_text(src)
    (w/'masks.inc').write_text("""static Z masks[32];
static float knobs[8];
#define PREFIX_RATE knobs[2]
#define PREFIX_PRIOR knobs[0]
#define PREFIX_ALPHA knobs[1]
#define PREFIX_WIDTH 32
""")
    (w/'host.c').write_text("""#define main original
#include "prefix.c"
#undef main
int main(void){
 if(fread(knobs,4,8,stdin)!=8||fread(masks,8,32,stdin)!=32)return 2;
 return original();
}
""")
    tool(w,'gcc','-O3','-ffp-contract=off','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK',
         f'-DLENGTH={size}','host.c','-o','encode')
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))

def link(w,params,size,stream,tail,edits=0):
    tool=r.s.backend().tool
    (w/'code.S').write_text(shorten(asm(params,len(tail)),edits))
    (w/'payload').write_bytes(stream+tail)
    digits=(w/'digits').read_bytes()
    tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,loader.ld',
         f'-DLENGTH={size}',f'-DFILTER_SIZE={size-4800}',f'-DNDIGITS={len(digits)}',
         f'-DPACKED={len(stream)}','-DSMALL','code.S','-o','packed')
    r.s.backend().strip_sections(w/'packed')
    image=(w/'packed').read_bytes()
    if not image.endswith(digits+stream+tail):
        raise ValueError('layout')
    return image

def price(w,params,inner,n):
    t=r.clock()
    front=r.normalize(inner[:n-4800])+inner[n-4800:n]
    masks=boot.expand((w/'digits').read_bytes())
    stream=r.s.backend().tool(w,'./encode',data=struct.pack('<8f32Q',*params,*masks)+front)
    image=link(w,params,n,stream,inner[n:])
    if subprocess.check_output(['./observe'],cwd=w,timeout=120)!=inner:
        raise ValueError('handoff')
    return image,dict(params=params,packed=len(stream),total=len(image),
                      sha=r.digest(image),cost=r.elapsed(t))

def tune(w,reference,corpus):
    t=r.clock()
    w.mkdir(parents=True)
    old=reference.read_bytes()
    prior=json.loads((HERE/'adaptive_reference.json').read_text())
    target=dict(r.cases(corpus))['calgary-solid']
    if r.digest(old)!=prior['winner'] or r.digest(target)!=prior['output']:
        raise ValueError('reference')
    (w/'digits').write_bytes(old[986:1086])
    host(w,29480)
    if link(w,BASE,29480,old[1086:13987],old[13987:])!=old:
        raise ValueError('rebuild')
    inner=subprocess.check_output(['./observe'],cwd=w,timeout=120)
    if r.digest(inner)!=INNER:
        raise ValueError('baseline')
    (w/'inner').write_bytes(inner)
    rows=[]
    def offer(params):
        image,row=price(w,params,inner,29480)
        if not rows and image!=old:
            raise ValueError('control')
        if not rows or row['total']<min(r['total'] for r in rows):
            (w/'winner.run').write_bytes(image)
            print(row['total'],params,flush=True)
        rows.append(row)
    offer(BASE)
    for index,tests in OPTIONS:
        best=min(rows,key=lambda row:row['total'])['params']
        for v in tests:
            offer((*best[:index],v,*best[index+1:]))
    winner=min(rows,key=lambda row:row['total'])
    (w/'packed').write_bytes((w/'winner.run').read_bytes())
    carry.observe(w,inner)
    carry.check_lean(w,len(inner))
    result=dict(rows=rows,best=winner,inner=INNER,target=r.digest(target),cost=r.elapsed(t))
    (w/'result.json').write_text(json.dumps(result))
    return result

POLICIES=(0,1,2,4,8,16,31)
def encode(w,cache,inner):
    import hashlib
    t=r.clock()
    w.mkdir(parents=True)
    for name,sha in [('signals','c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'),
                     ('levels','38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a')]:
        with (cache/name).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=sha:
                raise ValueError(name)
    if r.digest(inner)!=INNER:
        raise ValueError('inner')
    (w/'input').write_bytes(inner[-23977:-23973]+(cache/'signals').read_bytes())
    a,b=[(HERE/'pasqda'/n).read_text().split('#ifndef MINARC_CODER_ONLY')[0]
         for n in ('recode.cpp','validate.cpp')]
    a=r.once(r.once(a,'p>4095','p>32767'),'>>13','>>16')
    b=b.replace('8192','65536').replace('p>=4096','p>=32768')
    (w/'interval.h').write_text(a+b)
    setup=r.elapsed(t)
    rows=[]
    for policy in POLICIES:
        d=w/str(policy)
        d.mkdir()
        start=r.clock()
        (d/'levels').symlink_to((cache/'levels').resolve())
        r.s.backend().tool(d,'g++','-O3','-ffp-contract=off','-I',w,f'-DPOLICY={policy}',
                           HERE/'adaptive_encode.cpp','-o','encode')
        with (w/'input').open('rb') as f:
            subprocess.run(['./encode'],cwd=d,stdin=f,check=True)
        stream=(d/'main').read_bytes()
        row=dict(policy=policy,main=len(stream),sha=r.digest(stream),time=r.elapsed(start))
        print(row,flush=True)
        if not policy and stream!=inner[24680+42581:-23977]:
            raise ValueError('baseline drift')
        rows.append(row)
        (d/'receipt.json').write_text(json.dumps(row))
    result=dict(setup=setup,rows=rows,cost=r.elapsed(t))
    (w/'result.json').write_text(json.dumps(result))
    return result

def build(d,checkpoint,base,stream,policy,params,digits):
    import zipfile,grammar
    start=r.clock()
    d.mkdir(parents=True)
    if policy not in POLICIES or r.digest(base)!=INNER:
        raise ValueError('unrecognized reader')
    with zipfile.ZipFile(checkpoint) as z:
        src=z.read('runs/key5/decoder.cpp')
        table=z.read('src/c')
    if (r.digest(src)!='3f7acf01087b2c5d9c17b7cefafe9e707ea1b78c2877ce727f52262faffcb8a9' or
        r.digest(table)!='189144651f9594d45e5aa066e5f17d13ca0a449314a8fc2d7e7290ba001f88b5'):
        raise ValueError('unexpected source')
    code=r.once(src.decode(),'539642',str(42581+len(stream)))
    code=r.once(code,'q+b*(z-q>>13)+(b*(z-q&0x1fff)>>13)','q+((unsigned long long)(z-q)*b>>16)')
    code=r.once(code,'#include "expert.h"','#include "adaptive_expert.h"')
    (d/'c').write_bytes(table)
    (d/'decoder.cpp').write_text(code)
    (d/'learned.inc').write_bytes((HERE/'adaptive_plan.inc').read_bytes())
    (d/'packet.S').write_text('.section .stream,"a"\n.global packet,packet_end\npacket:\n.incbin "payload"\npacket_end:\n.section .note.GNU-stack,"",@progbits\n')
    tool=r.s.backend().tool
    flags=('-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 '
           '-fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib '
           '-ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables '
           '-fno-exceptions -fno-rtti -fno-pie -no-pie').split()
    tool(d,'g++','-I',d,'-I',HERE,'-I',HERE/'../../core/sfx',f'-DPOLICY={policy}',*flags,
         '-c','decoder.cpp','-o','decoder.o')
    packet=base[24680:24680+42581]+stream+base[-23977:]
    inner,_=grammar.emit(d,True,packet)
    if policy==0 and inner!=base:
        raise ValueError('control drift',len(inner),r.digest(inner))
    if not inner.endswith(packet):
        raise ValueError('packet')
    size=len(inner)-len(packet)+4800
    host(d,size)
    (d/'digits').write_bytes(digits)
    image,row=price(d,params,inner,size)
    row.update(policy=policy,main=len(stream),stream=r.digest(stream),inner=r.digest(inner),
               cost_with_build=r.elapsed(start))
    (d/'build.json').write_text(json.dumps(row))
    return row

REFINE=((1,[.075,.09,.11,.135]),(7,[0.,.02,.03,.05]),
        (2,[1.05e-10,1.25e-10,1.4e-10]),(3,[.4,.52,.6]),
        (4,[1.9,2.1,2.5]),(5,[1.1,1.35]),(6,[1.15,1.35]))

def refine(w,tuned):
    t=r.clock()
    w.mkdir()
    host(w,29480)
    (w/'digits').write_bytes((tuned/'digits').read_bytes())
    inner=(tuned/'inner').read_bytes()
    if r.digest(inner)!=INNER:
        raise ValueError('wrong reference')
    best=json.loads((tuned/'result.json').read_text())['best']
    rows=[]
    winner=(tuned/'winner.run').read_bytes()
    for index,tests in REFINE:
        key=best['params']
        for v in tests:
            params=[*key[:index],v,*key[index+1:]]
            image,row=price(w,params,inner,29480)
            rows.append(row)
            if len(image)<best['total']:
                winner,best=image,row
                print(best,flush=True)
    (w/'winner.run').write_bytes(winner)
    (w/'packed').write_bytes(winner)
    carry.observe(w,inner)
    carry.check_lean(w,len(inner))
    result=dict(rows=rows,best=best,cost=r.elapsed(t))
    (w/'result.json').write_text(json.dumps(result))
    return result

SOURCES=['adaptive.py','adaptive_expert.h','adaptive_plan.inc','adaptive_encode.cpp',
         'Adaptive.lean','adaptive_reference.json','handoff.c','partition_loader.S',
         'pasqda/recode.cpp','pasqda/validate.cpp','prefix.c','numeric.h','post.h',
         'patch.h','backoff.h','composition.h','../../core/sfx/raster.h','../calgary.sha256']

def fingerprints():
    return {p:r.digest((HERE/p).read_bytes()) for p in SOURCES}

def confirm_path(base,rows,options):
    j=0
    best=base
    for i,values in options:
        seed=list(best['params'])
        for v in values:
            params=[*seed[:i],v,*seed[i+1:]]
            if j>=len(rows) or list(rows[j]['params'])!=params:
                raise ValueError('coordinate search drift')
            if rows[j]['total']<best['total']:
                best=rows[j]
            j+=1
    if j!=len(rows):
        raise ValueError('trailing candidate')
    return best

def audit(d):
    tune,fine,encode,builds=(d[k] for k in ('tune','fine','encode','builds'))
    ref=json.loads((HERE/'adaptive_reference.json').read_text())
    base=tune['rows'][0]
    if (base['sha']!=ref['winner'] or base['total']!=ref['bytes'] or
        list(base['params'])!=list(BASE) or tune['inner']!=INNER or tune['target']!=ref['output']):
        raise ValueError('source evidence')
    if confirm_path(base,tune['rows'][1:],OPTIONS)!=tune['best']:
        raise ValueError('first pass')
    if confirm_path(tune['best'],fine['rows'],REFINE)!=fine['best']:
        raise ValueError('second pass')
    if any(tuple(x['policy'] for x in rows)!=POLICIES for rows in (encode['rows'],builds)):
        raise ValueError('control list')
    if builds[0]['sha']!=tune['best']['sha'] or builds[0]['inner']!=INNER:
        raise ValueError('failed to reproduce inner')
    for row,b in zip(encode['rows'],builds):
        if (row['main']!=b['main'] or row['sha']!=b['stream'] or
            list(b['params'])!=list(tune['best']['params'])):
            raise ValueError('stream drift')
    prices={}
    for row in tune['rows']+fine['rows']+builds:
        n=1086+row['packed']+37781+row.get('main',497026)+5702+18275
        if n!=row['total'] or prices.setdefault(row['sha'],n)!=n:
            raise ValueError('byte ledger')
    compacted=d['compact']
    if compacted['inner']!=INNER or [v['edits'] for v in compacted['rows']]!=[1,2,3,4]:
        raise ValueError('compact handoff')
    for row in compacted['rows']:
        n=row['loader']+fine['best']['packed']+558784
        if n!=row['total'] or prices.setdefault(row['sha'],n)!=n:
            raise ValueError('loader accounting')
    return prices

def certify(d):
    import tempfile
    prices=audit(d)
    code=(HERE/'Adaptive.lean').read_text()
    for label,ns in [('streams',[b['main'] for b in d['builds']]),('executables',list(prices.values()))]:
        code+=f'''
def {label} : List Nat := {ns}
theorem {label}Minimum : {min(ns)} ∈ {label} ∧ ∀ n ∈ {label}, {min(ns)} ≤ n :=
  Adaptive.measured _ _ (by decide)
'''
    with tempfile.TemporaryDirectory() as root:
        src=Path(root)/'Check.lean'
        src.write_text(code)
        subprocess.run(['lean','-DwarningAsError=true',src],check=True)
    return dict(winner=min(reversed(prices),key=prices.get),minimum=min(prices.values()),
                distinct=len(prices),proof=r.digest(code.encode()))

def finish(tuned,fine,encoded,builds,compacted):
    t=r.clock()
    result=dict(tune=tuned,fine=fine,compact=compacted,encode=encoded,builds=builds,sources=fingerprints())
    result['certificate']=certify(result)
    result['validation']=r.elapsed(t)
    costs=[compacted['cost'],tuned['cost'],fine['cost'],encoded['cost'],result['validation']]
    costs.extend(b['cost_with_build'] for b in builds)
    for k in ('cpu_s','wall_s'):
        result['sum_'+k]=round(sum(c[k] for c in costs),6)
    return result

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',nargs=5,type=Path,
                        metavar=('NEW_DIR','PR59_ELF','CALGARY','CACHE','CHECKPOINT'))
    args=parser.parse_args()
    if not args.run:
        result=json.loads((HERE/'adaptive.json').read_text())
        if result['sources']!=fingerprints() or result['certificate']!=certify(result):
            raise ValueError('evidence drift')
        print(result['certificate'])
        return
    w,ref,cal,cache,checkpoint=[v.resolve() for v in args.run]
    w.mkdir()
    tuned=tune(w/'t',ref,cal)
    fine=refine(w/'f',w/'t')
    inner=(w/'t/inner').read_bytes()
    encoded=encode(w/'e',cache,inner)
    builds=[build(w/f'b{m}',checkpoint,inner,(w/f'e/{m}/main').read_bytes(),m,
                  tuned['best']['params'],(w/'t/digits').read_bytes()) for m in POLICIES]
    compacted=compact(w/'c',w/'t',w/'f')
    d=finish(tuned,fine,encoded,builds,compacted)
    chosen=d['certificate']['winner']
    if chosen in {v['sha'] for v in compacted['rows']}:
        image=(w/'c/winner.run').read_bytes()
    elif chosen==fine['best']['sha']:
        image=(w/'f/winner.run').read_bytes()
    else:
        row=next(b for b in builds if b['sha']==chosen)
        exe=w/f"b{row['policy']}"/'packed'
        image=exe.read_bytes()
        if r.digest(image)!=chosen:
            raise ValueError('changed candidate')
        t=r.clock()
        data=subprocess.check_output([exe],cwd=exe.parent,env={},stdin=subprocess.DEVNULL,timeout=14400)
        if data!=dict(r.cases(cal))['calgary-solid']:
            raise ValueError('reconstruction failed')
        d['replay']=r.elapsed(t)
        for k in ('cpu_s','wall_s'):
            d['sum_'+k]+=d['replay'][k]
    if r.digest(image)!=chosen:
        raise ValueError('winner drift')
    (w/'winner.run').write_bytes(image)
    (w/'winner.run').chmod(0o700)
    (w/'adaptive.json').write_text(json.dumps(d,indent=2)+'\n')
    print(d['certificate'])

def shorten(src,n):
    if n>=1:
        # Compare and subtract set identical unsigned flags. After subtracting
        # the expected low 24 bits the shift alone tests equality modulo 2^24.
        src=r.once(src,'cmp eax,232','sub eax,232')
        src=r.once(src,'shl eax,8; cmp eax,59392','shl eax,8')
    if n>=2:
        # Retain the address of the null argv terminator as the empty pathname.
        src=r.once(src,'push rdx\n    push offset name','push rdx\n    push rsp; pop rsi\n    push offset name')
        src=r.once(src,'    lea rsi,[rdx+8]\n','')
    if n>=3:
        # Both send buffers and their ends fit below 4 GiB in this layout.
        src=r.once(src,'add rsi,rax\n    sub rdx,rax','add esi,eax\n    sub edx,eax')
    if n>=4:
        src=r.once(src,'    mov eax,[rsi-32]','    movss xmm6,[rsi-16]\n    mov eax,[rsi-32]')
        src=src.replace('movss xmm0,[rsi-16]','movaps xmm0,xmm6')
        src=r.once(src,'addss xmm0,[rsi-16]','addss xmm0,xmm6')
    return src

def compact(w,tuned,fine):
    start=r.clock()
    w.mkdir()
    best=json.loads((fine/'result.json').read_text())['best']
    old=(fine/'winner.run').read_bytes()
    inner=(tuned/'inner').read_bytes()
    if r.digest(inner)!=INNER or r.digest(old)!=best['sha']:
        raise ValueError('wrong parent')
    (w/'digits').write_bytes(old[986:1086])
    (w/'loader.ld').write_bytes((tuned/'loader.ld').read_bytes())
    r.s.backend().tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    rows=[]
    for n in range(1,5):
        t=r.clock()
        image=link(w,best['params'],29480,old[1086:-558784],inner[29480:],n)
        if subprocess.check_output(['./observe'],cwd=w,timeout=120)!=inner:
            raise ValueError('loader drift')
        row=dict(edits=n,total=len(image),loader=len(image)-best['packed']-558784,
                 sha=r.digest(image),cost=r.elapsed(t))
        rows.append(row)
        print(row,flush=True)
    (w/'winner.run').write_bytes(image)
    carry.observe(w,inner)
    carry.check_lean(w,len(inner))
    result=dict(rows=rows,inner=INNER,cost=r.elapsed(start))
    (w/'result.json').write_text(json.dumps(result))
    return result

if __name__=='__main__':
    main()
