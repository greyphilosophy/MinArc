"""Share one mask predictor between normalized x86 and seismic telemetry."""
import itertools, json, struct, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import adaptive as a
from adaptive import HERE, boot, carry, r

BASE='49099546e4b8726823aa870ccfc70dee9e80137f6bfd7e0c1ecf38c78a3d4a2f'
PARAMS=(.014,.11,1.15e-10,.6,2.,1.25,1.24,.04)
CUT=24680
N=CUT+4800
TAIL=558784
MODES=list(itertools.product(range(2),range(4),[0,1,2,3]))
tool=r.s.backend().tool

def host(w):
    a.host(w,N)
    src=(w/'prefix.c').read_text()
    src=r.once(src,'static float counts','static unsigned char mode[4],past[LENGTH];\nstatic float counts')
    src=r.once(src,'U c=1;', '''U c=1;
        if(i==24680){
            fprintf(stderr,"%ld",ftell(stdout));
            if(mode[1]&1) __builtin_memset(counts,0,sizeof counts);
            if(mode[1]&2) for(int j=0;j<6400;j++)for(int k=0;k<32;k++)weights[j][k]=PREFIX_PRIOR;
        }
        if(i>=24680 && mode[2]){
            Z lag;
            __builtin_memcpy(&lag,past+i-25,8);
            if(mode[2]==1) history=(history&255)|(lag<<8);
            if(mode[2]==2) history=(history&65535)|(lag<<16);
            if(mode[2]==3) history=(history&0xffffff)|(lag<<24);
        }''')
    src=r.once(src,'U byte=READ();','U byte=past[i]=READ();')
    for k in [2304,4352]:
        src=r.once(src,f'weights[{k}+',f'weights[(mode[0]?256:{k})+')
    src=r.once(src,'*h>>42','*h>>mode[3]')
    (w/'prefix.c').write_text(src)
    src=r.once((w/'host.c').read_text(),'return original();',
               'if(fread(mode,1,4,stdin)!=4 || mode[3]<42 || mode[3]>46)return 3; return original();')
    (w/'host.c').write_text(src)
    tool(w,'gcc','-O3','-ffp-contract=off','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK',
         f'-DLENGTH={N}','host.c','-o','encode')

def validate(mode):
    if len(mode)!=4 or tuple(mode[:3]) not in MODES or mode[3] not in range(42,47):
        raise ValueError("unsupported predictor or count-table size")

def source(mode):
    validate(mode[:4])
    tie,reset,lag,shift=mode[:4]
    s=a.shorten(a.asm(PARAMS,TAIL),4)
    if tie:
        s=r.once(s,'add eax,ecx','and eax,2047\n    add eax,256')
    s=r.once(s,'shr rax,42',f'shr rax,{shift}')
    s=r.once(s,'counts: .skip 33554432',f'counts: .skip {8<<(64-shift)}')
    extra=''
    if reset:
        extra+='cmp edi,offset outbuf+FILTER_SIZE\n    jne .kept\n    push rdi\n'
        if reset&1:
            extra+=f'    mov edi,offset counts\n    mov ecx,{2<<(64-shift)}\n    xor eax,eax\n    rep stosd\n'
        if reset&2:
            extra+='    mov edi,offset weights\n    mov ecx,6400*32\n    mov eax,[rsi-32]\n    rep stosd\n'
        extra+='    pop rdi\n.kept:\n'
    if lag:
        extra+=f'''    cmp edi,offset outbuf+FILTER_SIZE
    jb .local
    mov rax,[rdi-25]
    shl rax,{8*lag}
    and r8d,{(1<<(8*lag))-1}
    or r8,rax
.local:
'''
    if len(mode)==5:
        if reset or not lag or mode[4]!=1:
            raise ValueError("invalid compact route")
        extra=f"""cmp edi,offset outbuf+FILTER_SIZE
    jb .local
    mov rax,[rdi-25]
    shl r8,{64-8*lag}
    shrd r8,rax,{64-8*lag}
.local:
"""
    return r.once(s,'.byte_loop:\n','.byte_loop:\n    '+extra) if extra else s

def link(w,mode,digits,stream,tail):
    for name,data in [('digits',digits),('payload',stream+tail),('code.S',source(mode).encode())]:
        (w/name).write_bytes(data)
    tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,loader.ld',
        f'-DLENGTH={N}',f'-DFILTER_SIZE={CUT}',f'-DNDIGITS={len(digits)}',
        f'-DPACKED={len(stream)}','-DSMALL','code.S','-o','packed')
    r.s.backend().strip_sections(w/'packed')
    image=(w/'packed').read_bytes()
    if not image.endswith(digits+stream+tail):
        raise ValueError('layout')
    return image

def encode(w,front,mode,masks):
    validate(mode)
    import tempfile
    # A regular file allows the encoder to record its exact output position.
    with tempfile.TemporaryFile() as out:
        p=subprocess.run(['./encode'],cwd=w,stdout=out,stderr=subprocess.PIPE,check=True,
            input=struct.pack('<8f32Q4B',*PARAMS,*masks,*mode)+front)
        out.seek(0)
        return out.read(),int(p.stderr)

def run(w,ref,cal):
    start=r.clock()
    w.mkdir()
    old=ref.read_bytes()
    target=dict(r.cases(cal))['calgary-solid']
    receipt=json.loads((HERE/'adaptive_reference.json').read_text())
    if r.digest(old)!=BASE or r.digest(target)!=receipt['output']:
        raise ValueError('reference')
    host(w)
    digits=old[977:1077]
    masks=boot.expand(digits)
    initial=(0,0,0,42)
    if link(w,initial,digits,old[1077:-TAIL],old[-TAIL:])!=old:
        raise ValueError('control')
    inner=subprocess.check_output(['./observe'],cwd=w,timeout=120)
    if r.digest(inner)!=a.INNER:
        raise ValueError('inner')
    front=r.normalize(inner[:CUT])+inner[CUT:N]
    rows=[]
    def measure(mode,masks):
        digits=boot.encode(masks)
        stream,pos=encode(w,front,mode,masks)
        image=link(w,mode,digits,stream,inner[N:])
        if subprocess.check_output(['./observe'],cwd=w,timeout=120)!=inner:
            raise ValueError(('handoff',mode))
        row=dict(mode=mode,digits=digits.hex(),code=len(image)-TAIL-len(stream)-len(digits),
            x86=pos,seismic_and_flush=len(stream)-pos,total=len(image),sha=r.digest(image))
        if not rows and image!=old:
            raise ValueError('control encoding')
        if not rows or row['total']<min(x['total'] for x in rows):
            (w/'winner.run').write_bytes(image)
        rows.append(row)
        print(len(rows),mode,len(image),pos,len(stream)-pos,flush=True)
    for mode in MODES:
        measure((*mode,42),masks)
    best=min(rows,key=lambda x:x['total'])['mode']
    for shift in [43,44,45,46]:
        measure((*best[:3],shift),masks)
    d=dict(rows=rows,stage=r.elapsed(start),output=r.digest(target),inner=r.digest(inner))
    (w/'grid.json').write_text(json.dumps(d))

def screen(w,ref):
    start=r.clock()
    old=ref.read_bytes()
    if r.digest(old)!=BASE:
        raise ValueError('input')
    w.mkdir()
    host(w)
    digits=old[977:1077]
    if link(w,(0,0,0,42),digits,old[1077:-TAIL],old[-TAIL:])!=old:
        raise ValueError('reference')
    inner=subprocess.check_output(['./observe'],cwd=w,timeout=120)
    if r.digest(inner)!=a.INNER:
        raise ValueError('reference inner')
    front=r.normalize(inner[:CUT])+inner[CUT:N]
    masks=boot.expand(digits)
    mode=(0,0,3,42)
    history=[]
    with ThreadPoolExecutor(5) as pool:
        def score(m):
            stream,pos=encode(w,front,mode,m)
            return [len(boot.encode(m)),pos,len(stream)-pos]
        best=score(masks)
        for k in range(31,0,-1):
            candidates=[]
            for mask in MOVES:
                m=masks.copy()
                m[k]=mask
                candidates.append(m)
            prices=list(pool.map(score,candidates))
            index=min(range(len(prices)),key=lambda j:sum(prices[j]))
            if sum(prices[index])<sum(best):
                masks=candidates[index]
                best=prices[index]
            history.append(prices)
            print(k,best,flush=True)
    (w/'screen.json').write_text(json.dumps(dict(history=history,masks=masks,stage=r.elapsed(start))))
MOVES=[0,255,0xff00,0xff0000,0xffff,0xff000000,0xf0,0x0f]

def path(d):
    masks=boot.expand(bytes.fromhex(d['rows'][0]['digits']))
    best=[100,12580,212]
    yield masks.copy(),best
    history=d['screen']['history']
    if len(history)!=31:
        raise ValueError('screen incomplete')
    for k,prices in zip(range(31,0,-1),history):
        if len(prices)!=len(MOVES):
            raise ValueError('move missing')
        for mask,price in zip(MOVES,prices):
            if len(price)!=3 or min(price)<0 or price[0]!=len(boot.encode(masks[:k]+[mask]+masks[k+1:])):
                raise ValueError('screen price')
        index=min(range(len(prices)),key=lambda j:sum(prices[j]))
        if sum(prices[index])<sum(best):
            masks[k]=MOVES[index]
            best=prices[index]
            yield masks.copy(),best
    if masks!=d['screen']['masks']:
        raise ValueError('screen drift')

def finalists(w,g,m,ref):
    start=r.clock()
    d=json.loads((g/'grid.json').read_text())
    d['screen']=json.loads((m/'screen.json').read_text())
    w.mkdir()
    host(w)
    old=ref.read_bytes()
    if r.digest(old)!=BASE or link(w,(0,0,0,42),old[977:1077],old[1077:-TAIL],old[-TAIL:])!=old:
        raise ValueError('control')
    inner=subprocess.check_output(['./observe'],cwd=w,timeout=120)
    if r.digest(inner)!=a.INNER:
        raise ValueError('inner')
    front=r.normalize(inner[:CUT])+inner[CUT:N]
    (w/'winner.run').write_bytes((g/'winner.run').read_bytes())
    mode=(0,0,3,42,1)
    for masks,expected in path(d):
        digits=boot.encode(masks)
        stream,pos=encode(w,front,mode[:4],masks)
        if [len(digits),pos,len(stream)-pos]!=expected:
            raise ValueError('screen replay')
        image=link(w,mode,digits,stream,inner[N:])
        if subprocess.check_output(['./observe'],cwd=w,timeout=120)!=inner:
            raise ValueError('compact handoff')
        if len(image)<min(row['total'] for row in d['rows']):
            (w/'winner.run').write_bytes(image)
        d['rows'].append(dict(mode=mode,digits=digits.hex(),code=len(image)-TAIL-len(stream)-len(digits),
            x86=pos,seismic_and_flush=len(stream)-pos,total=len(image),sha=r.digest(image)))
        print(len(image),expected,flush=True)
    winner=min(d['rows'],key=lambda x:x['total'])
    image=(w/'winner.run').read_bytes()
    if r.digest(image)!=winner['sha'] or len(image)!=winner['total']:
        raise ValueError('winner drift')
    (w/'packed').write_bytes(image)
    carry.observe(w,inner)
    carry.check_lean(w,len(inner))
    (w/'winner.run').chmod(0o700)
    d['finalists']=r.elapsed(start)
    (w/'linked.json').write_text(json.dumps(d))

def certify(d):
    import tempfile
    rows=d['rows']
    if rows[0]['sha']!=BASE or rows[0]['total']!=572716 or d['inner']!=a.INNER or (
        d['output']!=json.loads((HERE/'adaptive_reference.json').read_text())['output']):
        raise ValueError('baseline drift')
    grid=[[*m,42] for m in MODES]
    best=min(rows[:32],key=lambda x:x['total'])['mode']
    grid.extend([*best[:3],s] for s in [43,44,45,46])
    if [v['mode'] for v in rows[:36]]!=grid or any(v['digits']!=rows[0]['digits'] for v in rows[:36]):
        raise ValueError('grid')
    selected=list(path(d))
    if len(rows)!=36+len(selected):
        raise ValueError('finalist count')
    for row,(masks,price) in zip(rows[36:],selected):
        if row['mode']!=[0,0,3,42,1] or row['digits']!=boot.encode(masks).hex() or (
                [len(boot.encode(masks)),row['x86'],row['seismic_and_flush']]!=price):
            raise ValueError('finalist mismatch')
    costs=[]
    for row in rows:
        cost=[row['code'],len(bytes.fromhex(row['digits'])),row['x86'],row['seismic_and_flush']]
        if min(cost)<0 or sum(cost)+TAIL!=row['total']:
            raise ValueError('ledger')
        costs.append('⟨'+','.join(map(str,cost))+'⟩')
    winner=min(rows,key=lambda v:v['total'])
    source=(HERE/'Shared.lean').read_text()+'\nopen Shared\ndef trials : List Cost := ['+','.join(costs)+']\n'
    source+=f"theorem measured : minimum {winner['total']} trials = true := by decide\n"
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/'Verified.lean'
        file.write_text(source)
        subprocess.run(['lean','-DwarningAsError=true',file],check=True,timeout=300)
    return dict(sha=winner['sha'],total=winner['total'],distinct=len(set(v['sha'] for v in rows)),
                proof=r.digest(source.encode()))

def sources():
    return {p:r.digest((HERE/p).read_bytes()) for p in ['shared.py','Shared.lean','adaptive.py',
        'adaptive_reference.json','boot.py','carry.py','Carry.lean','handoff.c','prefix.c',
        'partition_loader.S','pasqda/image.ld','../calgary.sha256','regions.py']}

def finish(w):
    start=r.clock()
    d=json.loads((w/'linked.json').read_text())
    d['sources']=sources()
    d['certificate']=certify(d)
    d['validation']=r.elapsed(start)
    for k in ('cpu_s','wall_s'):
        d['sum_'+k]=round(sum(t[k] for t in [d['stage'],d['screen']['stage'],d['finalists'],d['validation']]),6)
    (w/'shared.json').write_text(json.dumps(d,indent=2)+'\n')
    print(d['certificate'],d['sum_cpu_s'],d['sum_wall_s'])

if __name__=='__main__':
    if len(sys.argv)==1:
        d=json.loads((HERE/'shared.json').read_text())
        if sources()!=d['sources'] or certify(d)!=d['certificate']:
            raise ValueError('certificate drift')
        print(d['certificate'])
    else:
        root,ref,cal=map(Path,sys.argv[1:])
        root.mkdir()
        run(root/'grid',ref,cal)
        screen(root/'masks',ref)
        finalists(root/'final',root/'grid',root/'masks',ref)
        finish(root/'final')
