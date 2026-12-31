from package import *
def masks(ds):return struct.pack('<32Q',*[int.from_bytes(x,'big') for x in ds[:-1].split(b'B')])
def rebuild(row,side,test=False):
    d=OUT/row['name']
    front=row['front']
    size=front+4800
    inner=(d/'inner').read_bytes()
    require(sha(inner)==row['inner'])
    coded=run(d/'screen',data=masks(side)+normalize(inner[:front])+inner[front:size])
    if side==(S/'digits').read_bytes():require(len(coded)==row['packed'])
    P('payload').write_bytes(coded+inner[size:])
    P('digits').write_bytes(side)
    s=(d/'prefix.S').read_text().replace('or r13b,255','mov r13b,255').replace('mov r8b,r10b; pop rdi; mov [rdi],r10b\n    inc edi','xchg eax,r10d; mov r8b,al; pop rdi; stosb')
    s=s.replace('sub esi,121',f'sub esi,{len(side)+16}').replace('[rsi+125]',f'[rsi+{len(side)+20}]')
    P('s.S').write_text(s)
    for check in ([True,False] if test else [False]):
        run('gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,'+str(S/'loader.ld'),f'-DLENGTH={size}',f'-DPACKED={len(coded)}',f'-DFILTER_SIZE={front}',*(['-DCHECK'] if check else []),'s.S','-o','out.run')
        elf=strip('out.run')
        if check:require(run('./out.run')==inner)
    require(len(elf)==row['main']+61758+len(coded)+986+len(side))
    return len(coded),elf
def sides():return [(S/'digits').read_bytes(),bytes.fromhex('42ff42ff0042ffc742c742e700c04278ffe042c0c7c0ff42ff008080fc42c78080ff424280fce0e000e0e042f8c042f842d800004242ff80c742e042c7fe004242ffff42388042fcff42fee7008042c0c7f84203fe42c7014242c0ff42ff010000424242')]
def both(row):
    os.chdir(OUT/row['name'])
    t=clock()
    a=[]
    with tempfile.TemporaryDirectory() as td:
        os.chdir(td)
        for side in sides():
            packed,elf=rebuild(row,side,True)
            a.append(dict(name=row['name'],main=row['main'],packed=packed,loader=986+len(side),total=len(elf),sha=sha(elf)))
            shutil.copy('out.run',OUT/row['name']/('outer%d.run'%len(side)))
            print(a[-1],flush=True)
        os.chdir(ROOT)
    return dict(rows=a,time=elapsed(t))
if __name__=='__main__':
    t=clock()
    data=json.loads(P('search.json').read_text())
    v=sorted(data['rows'],key=lambda x:x['total'])
    allrows=[both(v[0])]+batch(both,v[1:],3)
    P('outer.json').write_text(json.dumps(dict(batch=allrows,time=elapsed(t)),indent=2))
