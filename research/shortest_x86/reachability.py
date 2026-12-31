"""Exact additive search over a bounded family of compact.S emitters."""
from pathlib import Path
import json, os, subprocess, time, sys, tempfile
from collections import Counter
import re
from frontier import r, HERE
from inline_match import OLD

BASE='a8723afc32e7248cc8f70254938f4fb1e71ca73f8afb9da2e4505ea48aba3ab1'
INNER='694dacf95043a26ab4634baf91342e31cbeab450f12def9e311b972ce2880a2a'
TARGET='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
# Disjoint, straight-line local alternatives. No branch targets inside sites.
PAIRS=[
 ('xor eax,eax', ''), # lodsb defines al, full eax overwritten later
 ('mov r10d,1','push 1; pop r10'),
 ('mov ecx,256','xor ecx,ecx; inc ch'),
 ('add ecx,2048','add ch,8'),
 ('cmp ecx,6400','cmp ch,25'),
 ('cmp ecx,32','cmp cl,32'),
 ('cmp edx,16','cmp dl,16'),
 ('cmp r11d,8','cmp r11b,8'),
 ('mov esi,1','push 1; pop rsi'),
 ('mov edi,eax','xchg edi,eax'),
 ('mov rdx,rsp','push rsp; pop rdx'),
 ('mov eax,1','push 1; pop rax'),
 ('mov edx,offset packet_end\n    sub edx,esi','mov edx,558948'),
 ('mov r15d,offset packet\n    mov r14d,[r15]\n    bswap r14d\n    add r15d,4',
  'mov r15d,offset packet+4; mov r14d,[r15-4]; bswap r14d'),
 ('shl r13d,8\n    or r13b,255','inc r13d; shl r13d,8; dec r13d'),
 ('movzx eax,r10b\n    or r8,rax\n    mov [r9],al','mov r8b,r10b; mov [r9],r10b'),
 ('mov eax,[rdi]\n    and eax,0xfffffffe','mov eax,[rdi]; and al,254'),
 ('and eax,0xffffff\n    cmp eax,232','shl eax,8; cmp eax,59392'),
 ('xor r10d,r10d\n    push r10','push 0; xor r10d,r10d'),
 ('mov eax,319','xor eax,eax; mov ax,319'),
 ('mov eax,322','xor eax,eax; mov ax,322'),
 ('xor edx,edx','sub edx,edx'),
 ('xor ecx,ecx','sub ecx,ecx'),
 ('xor r8d,r8d','sub r8d,r8d'),
 ('xor r11d,r11d','sub r11d,r11d'),
 ('xor ebp,ebp','sub ebp,ebp'),
 ('xor r12d,r12d','sub r12d,r12d'),
 ('xorps xmm1,xmm1','pxor xmm1,xmm1'),
 ('movss xmm0,[one]','movd xmm0,DWORD PTR [one]'),
 ('movss xmm0,[scale]','movd xmm0,DWORD PTR [scale]'),
 ('movss xmm0,[decay]','movd xmm0,DWORD PTR [decay]'),
 ('movss xmm0,[rax+4]','movd xmm0,DWORD PTR [rax+4]'),
 ('movss xmm0,[rax]','movd xmm0,DWORD PTR [rax]'),
 ('movss [rdi],xmm0','movd DWORD PTR [rdi],xmm0'),
 ('movaps xmm0,[features+rcx]','movups xmm0,[features+rcx]'),
 ('movaps [rdi+rcx],xmm0','movups [rdi+rcx],xmm0'),
 ('shufps xmm1,xmm1,0','pshufd xmm1,xmm1,0'),
 ('add ecx,4','add cl,4'),
 ('add edx,4','add dl,4'),
 ('add ecx,16','add cl,16'),
 ('xor edi,4','xor dil,4'),
 ('mov esi,offset name+6','lea rsi,[rdx+8]'), # empty pathname from argv terminator

]
# Optional constant-base addressing. rsi is dead until memfd_create.
FLOATS={'prior':0,'alpha':4,'upper':8,'lower':12,'one':16,'scale':20,'rate':24,'rates+rdx':28,'decay':44}

def source(mode,bits):
    src=(HERE/'compact.S').read_text()
    # Label each independent site before substitution to prevent cascading.
    for i,(a,b) in enumerate(PAIRS):
        if a not in src:raise ValueError(a)
        src=src.replace(a,f'@@{i}@@')
    def expand(m):
        i=int(m[1])
        return f'begin{i}_MARK:\n'+PAIRS[i][bits[i]]+f'\nend{i}_MARK:'
    count=iter(range(200))
    src=re.sub(r'@@(\d+)@@',lambda m:expand(m).replace('MARK',str(next(count))),src)
    # Explicit near branches fix the displacement width of the long spans.
    for target,opcode in [('.byte_loop',130),('.bit_loop',130)]:
        op='jb'
        src=src.replace(op+' '+target,f'.byte 15,{opcode}; .long {target} - . - 4')
    src=src.replace('jne .fail','jumpStart: jne .fail\njumpEnd:')
    if mode:
        src=src.replace('mov edi,offset name','lea edi,[rsi-2]')
        src=src.replace('mov eax,[prior]','mov esi,offset prior; mov eax,[prior]')
        for label,offset in FLOATS.items():
            src=src.replace('['+label+']','[rsi+'+str(offset)+('+rdx' if label=='rates+rdx' else '')+']')
    if mode==2:
        # ESI points just past 48 constant bytes and 105 mask bytes.
        src=src.replace('mov esi,offset prior','sub esi,121').replace('lea edi,[rsi-2]','lea edi,[rsi-34]')
        src=re.sub(r'\[rsi\+(\d+)',lambda m:'[rsi'+format(int(m[1])-32,'+d'),src)
    return src.replace('.asciz "minarc"','.asciz "m"').replace('offset name+6','offset name+1')

def assemble(w,mode,bits):
    (w/'variant.S').write_text(source(mode,bits))
    r.s.backend().tool(w,'gcc','-static','-nostdlib','-no-pie','-Wl,--build-id=none',
        '-Wl,-T,loader.ld','-DLENGTH=29544','-DPACKED=12940','-DFILTER_SIZE=24744',
        'variant.S','-o','variant')
    sym={name:int(addr,16) for line in subprocess.check_output(['nm','variant'],cwd=w,text=True).splitlines()
         if len(parts:=line.split())==3 for addr,_,name in [parts]}
    lengths=[0]*len(PAIRS)
    for label,addr in sym.items():
        if label.startswith('begin'):
            lengths[int(label[5:].split('_')[0])]+=sym['end'+label[5:]]-addr
    r.s.backend().strip_sections(w/'variant')
    return (w/'variant').read_bytes(),lengths,sym['jumpEnd']-sym['jumpStart']

def launch(w,name):
    # Observe the Linux exec transition of our own child, then reuse the
    # receipt for the already verified deterministic second stage.
    start=r.clock()
    with subprocess.Popen(['./'+name],cwd=w,env={},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE) as p:
        try:
            exe=Path('/proc')/str(p.pid)/'exe'
            while p.poll() is None and time.monotonic()-start[0]<120:
                if 'memfd:m' in os.readlink(exe):
                    inner=exe.read_bytes()
                    break
                time.sleep(.002)
            else:raise ValueError('no exec')
        finally:
            if p.poll() is None:p.kill()
        if p.stdout.read():raise ValueError('early output')
    if r.digest(inner)!=INNER:raise ValueError('unexpected inner image')
    return inner,r.elapsed(start)

def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=1)+'\n')
    tmp.replace(path)

def frontier(fixed,sites):
    # The jump width is relaxed independently of its displacement.
    # Key = (remaining grammar, cost). Sum multiplicities at each merge.
    counts={fixed:1}
    widths=[]
    preferred=[]
    for a,b in sites:
        out=Counter()
        for k,n in counts.items():
            out[k+a]+=n
            out[k+b]+=n
        counts=out
        widths.append(len(out))
        preferred.append(int(b<a))
    return dict(lower=min(counts),widths=widths,prices=sorted(map(list,counts.items())),
                key=preferred[:-1],paths=sum(counts.values()))

def trial(w,mode,key,expected=None):
    t=r.clock()
    elf,widths,jump=assemble(w,mode,key)
    if not elf.endswith((w/'digits').read_bytes()+(w/'payload').read_bytes()):
        raise ValueError('changed stream')
    fixed=len(elf)-sum(widths)-jump
    if expected is not None:
        if (expected['fixed']!=fixed or jump not in (2,6) or
            widths!=[pair[i] for pair,i in zip(expected['sites'][:-1],key,strict=True)]):
            raise ValueError('nonadditive site')
    inner,replay=launch(w,'variant')
    if inner!=(w/'inner').read_bytes():raise ValueError('handoff mismatch')
    return dict(size=len(elf),sha=r.digest(elf),jump=jump,inner=r.digest(inner),
                replay=replay,timing=r.elapsed(t)),widths,fixed

def setup(w,base,corpus):
    t=r.clock()
    raw=base.read_bytes()
    if r.digest(raw)!=BASE:raise ValueError('expected delta8 reference')
    if not (w/'reference').exists():r.s.write(w/'reference',raw)
    if (w/'reference').read_bytes()!=raw:raise ValueError('stale reference')
    inner,replay=launch(w,'reference')
    (w/'inner').write_bytes(inner)
    (w/'digits').write_bytes(raw[-571993:-571888])
    (w/'payload').write_bytes(raw[-571888:])
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    target=bytearray()
    for row in OLD['verified']['members']:
        buf=(corpus/row['name']).read_bytes()
        if len(target)!=row['offset'] or len(buf)!=row['size'] or r.digest(buf)!=row['sha256']:
            raise ValueError(row['name'])
        target.extend(buf)
    if r.digest(target)!=TARGET or len(target)!=3141622:raise ValueError('Calgary')
    return dict(reference=BASE,inner=INNER,output=TARGET,bytes=len(target),members=14,
                replay=replay,timing=r.elapsed(t))

def explore(w,mode):
    start=r.clock()
    n=len(PAIRS)
    x,a,fa=trial(w,mode,[0]*n)
    y,b,fb=trial(w,mode,[1]*n)
    if fa!=fb:raise ValueError('baseline')
    sites=list(map(list,zip(a,b)))+[[2,6]]
    row=dict(fixed=fa,sites=sites,mode=mode,baseline=x,alternate=y,**frontier(fa,sites))
    control=[int(i in (8,11)) for i in range(n)]
    row['control']=trial(w,mode,control,row)[0]
    if mode==0 and row['control']['sha']!=BASE:raise ValueError('reference rebuild')
    best=trial(w,mode,row['key'],row)[0]
    if best['size']!=row['lower']:raise ValueError('relaxation not tight, refine')
    (w/f'min{mode}').write_bytes((w/'variant').read_bytes())
    row.update(best=best,status='attained',neighbors=[])
    for i in range(n):
        key=row['key'].copy()
        key[i]^=1
        row['neighbors'].append(trial(w,mode,key,row)[0])
    row['timing']=r.elapsed(start)
    return row

def fingerprint():
    return r.digest(b''.join((HERE/f).read_bytes() for f in
             ['compact.S','pasqda/image.ld','reachability.py','Reachability.lean'])+BASE.encode())

def search(w,base,corpus):
    w.mkdir(exist_ok=True)
    state=w/'frontier.json'
    if state.exists():
        a=json.loads(state.read_text())
        if a['fingerprint']!=fingerprint():raise ValueError('stale frontier')
    else:
        a=dict(fingerprint=fingerprint(),regions=[],open=[0,1,2],outside='unresolved')
    a['setup']=setup(w,base,corpus)
    save(state,a)
    while a['open']:
        m=a['open'][0]
        row=explore(w,m)
        a['regions'].append(row)
        a['open'].pop(0)
        save(state,a)
        print(m,row['lower'],row['timing'],flush=True)
    return a
