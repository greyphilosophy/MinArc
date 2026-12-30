"""Cross predictor proposals with the unified loader and check the emitted instructions."""
from pathlib import Path
import argparse, json, subprocess, tempfile, resource
from concurrent.futures import ThreadPoolExecutor
import boot, equivalence as eq, predictor_grid as grid, z3_semantics
from approximate import MASKS
from reachability import save
from frontier import HERE,r
from emulated_loader import unpack
from unified import load_corpus

LOG_INNER='8824e53b56dcc8c028b1b07cef82732b07954e929cd1f09f798502f079b4e729'
DEPS={
    'c':'189144651f9594d45e5aa066e5f17d13ca0a449314a8fc2d7e7290ba001f88b5',
    'raster.h':'3aa790bce18f3d7e3bb83804829bedc1c64b45b65af106a23a038ffebff12833',
    'learned.inc':'a96087671212f207da376c6f9f6e37f48a0a658977902281281dd4f5524408e1',
    'numeric.h':'fe32ec24ac844b7cdecb3c91f1b06d15cec053b6704077958aa2479b7ae733fa',
    'packet.S':'d5cf0164b9701fa758c1efb73a263085affd41f3d557f0869f3a6c6124a09a4c',
    'image.ld':'8322758661da7431442ac804bd0b0e3301b611f8f374a0afaf2f6e5a4465e70b'}
FLAGS='-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 -fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib -ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables -fno-exceptions -fno-rtti -fno-pie -no-pie'.split()


def checked(path,sha):
    data=path.read_bytes()
    if r.digest(data)!=sha:raise ValueError(path)
    return data


def image(w,cache,main,header):
    inner=checked(cache/'inner',grid.CACHE['inner'])
    packet=inner[24744:24744+42581]+main+inner[-23977:]
    code=checked(cache/'decoder.cpp',grid.CACHE['decoder.cpp']).decode()
    (w/'decoder.cpp').write_text(r.once(code,'539771',str(42581+len(main))))
    (w/'expert.h').write_text(header)
    for name,sha in DEPS.items():
        (w/name).write_bytes(checked(cache/'region/src'/name,sha))
    # Quoted includes resolve locally before the shared repository headers.
    def tool(*cmd):subprocess.run(cmd,cwd=w,check=True,stderr=subprocess.PIPE)
    tool('g++','-I',w,'-I',HERE,*FLAGS,'-c','decoder.cpp','-o','decoder.o')
    (w/'payload').write_bytes(packet)
    tool('gcc','-c','packet.S','-o','packet.o')
    tool('ld','--build-id=none','-T','image.ld','decoder.o','packet.o','-o','inner')
    r.s.backend().strip_sections(w/'inner')
    blob=(w/'inner').read_bytes()
    if not blob.endswith(packet):raise ValueError('layout')
    return blob,len(blob)-len(packet)


def loader(w,inner,front):
    n=front+4800
    boot.host(w,n)
    packed=boot.compress(w,r.normalize(inner[:front])+inner[front:n],MASKS)
    (w/'digits').write_bytes(boot.encode(MASKS))
    (w/'payload').write_bytes(packed+inner[n:])
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    asm=(HERE/'unified.S').read_text()
    # Reuse round 17's minimizing expressions. None of the instruction
    # lengths depend on the remapped 32-bit sizes in these packets.
    row=json.loads((HERE/'round17.json').read_text())
    top=row['finalists'][0]
    key=row['frontier']['regions'][top['region']]['key']
    sites=eq.choices(asm,dict(outbuf=256,masks=0,cells=819200,weights=0,digits_end=2048,packet=2048))
    src=eq.rename(eq.realize(asm,sites,key),top['dest'])
    (w/'prefix.S').write_text(r.once(src,'mov edx,558948',f'mov edx,{len(inner)-n}'))
    r.s.backend().tool(w,'gcc','-static','-nostdlib','-no-pie','-Wl,--build-id=none',
        '-Wl,-T,loader.ld',f'-DLENGTH={n}',f'-DPACKED={len(packed)}',f'-DFILTER_SIZE={front}',
        'prefix.S','-o','candidate.run')
    r.s.backend().strip_sections(w/'candidate.run')
    elf=(w/'candidate.run').read_bytes()
    if not elf.endswith(packed+inner[n:]):raise ValueError('changed packet')
    return elf,len(packed)


def price(w,cache,name,main,header):
    start=r.clock()
    w.mkdir(exist_ok=True,parents=True)
    inner,front=image(w,cache,main,header)
    blob,packed=loader(w,inner,front)
    audit=z3_semantics.audit(blob)
    if name=='log' and r.digest(inner)!=LOG_INNER:raise ValueError('log rebuild')
    row=dict(name=name,main=len(main),stream=r.digest(main),inner=r.digest(inner),
             packed=packed,loader=len(blob)-len(main)-61758-packed,total=len(blob),
             sha=r.digest(blob),z3=audit,timing=r.elapsed(start))
    save(w/'row.json',row)
    print(name,len(main),packed,len(blob),flush=True)
    return row


def price_all(root,cache):
    import pred_discovery
    t=r.clock()
    screen=json.loads((root/'pred/discovery.json').read_text())
    rows=json.loads((root/'grid/full.json').read_text())['rows']
    menu=[]
    for k,row in enumerate(rows):
        i,j=row['key']
        stream=checked(root/f'grid/f{i}{j}/trial.bin',row['sha'])
        menu.append(('log' if k==0 else 'cross',stream,grid.header(i,j)))
    for i,row in enumerate(screen['rows']):
        menu.append((f'gate{i}',checked(root/f'pred/{i}/trial.bin',row['stream']),
                     pred_discovery.header(row['key'])))
    def one(args):return price(root/args[0],cache,*args)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(one,menu))
    save(root/'prices.json',dict(rows=results,timing=r.elapsed(t)))


def joint(root,cache):
    import pred_discovery
    t=r.clock()
    rows=json.loads((root/'grid/full.json').read_text())['rows']
    menu=[]
    screens=[]
    for k,row in enumerate(rows):
        fold=root/f"grid/f{row['key'][0]}{row['key'][1]}"
        w=root/f'blend{k}'
        initial=grid.header(*row['key'])
        a=pred_discovery.demo(w,fold/'forecast',fold/'side.bin',expected_trace=row['trace'],
                              expected_main=row['sha'],base=initial)
        screens.append(a)
        for i,option in enumerate(a['rows'][1:],1):
            menu.append((f'combo{k}{i}',checked(w/str(i)/'trial.bin',option['stream']),
                         pred_discovery.header(option['key'],initial)))
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda args:price(root/args[0],cache,*args),menu))
    save(root/'joint.json',dict(rows=results,screens=screens,timing=r.elapsed(t)))


def read(path):
    return json.loads(path.read_text())


def prepare_cache(stage15,previous,cache):
    """Regenerate a compatible cache from the project's own round 15 and 17 products."""
    import discovery_layout
    import unified_payload
    t=r.clock()
    cache.mkdir(parents=True)
    old=discovery_layout.reference()[1]
    inner,stats=unpack(checked(previous,old['sha']),timeout=900)
    if r.digest(inner)!=old['inner']:raise ValueError('prior handoff')
    (cache/'inner').write_bytes(inner)
    src=(stage15/'base/0/decoder.cpp').read_text()
    for token,new in [('GEO_MEMORY 8','GEO_MEMORY 6'),('GEO_CAP 10','GEO_CAP 8'),
                      ('../../core/sfx/raster.h','raster.h'),('539773','539771'),('42583','42581')]:
        src=r.once(src,token,new)
    (cache/'decoder.cpp').write_text(src)
    deps=cache/'region/src'
    deps.mkdir(parents=True)
    for name,path in {'c':stage15/'c','learned.inc':stage15/'case0/learned.inc',
                      'packet.S':stage15/'base/0/packet.S','image.ld':stage15/'base/0/image.ld',
                      'raster.h':HERE.parents[1]/'core/sfx/raster.h','numeric.h':HERE/'numeric.h'}.items():
        (deps/name).write_bytes(checked(path,DEPS[name]))
    for name in ['levels','signals']:
        (cache/name).symlink_to((stage15/name).resolve())
    grid.validate(cache)
    control=grid.train(cache/'baseline',cache,None,grid.N)
    if control['sha']!=unified_payload.MAIN or control['trace']!=unified_payload.TRACE:
        raise ValueError('baseline forecast')
    result=dict(handoff=stats,control=control,timing=r.elapsed(t))
    save(cache/'prepare.json',result)
    return result


def byte_search(target,elf):
    import elf_frontier, general_x86 as raw, fallthrough
    t=r.clock()
    return dict(elf=elf_frontier.demo(elf),fallthrough=fallthrough.demo(target),
        conservative=raw.demo(unicorn=True),
        strict=raw.solve(target,max_bytes=2,fuel=3*len(target)+2,trials=512,strict=True),
        witness=raw.solve(b'\1',max_bytes=3,fuel=4,trials=75000,strict=True),
        timing=r.elapsed(t))


def replay(blob,corpus):
    # Only the known build can pass this gate. Never run speculative raw bytes.
    import discovery_range
    if r.digest(blob) not in (discovery_range.ELF,'10a7288e08972bd5180b469a4a03d11690a38bb8197147504b1e134e362dd907'):raise ValueError('unrecognized executable')
    start=r.clock()
    target=load_corpus(corpus)
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory() as wd:
        dest=Path(wd)/'restore'
        dest.write_bytes(blob)
        dest.chmod(0o700)
        result=subprocess.check_output(['./restore'],cwd=wd,env={},stdin=subprocess.DEVNULL,timeout=10800)
        if result!=target or list(Path(wd).iterdir())!=[dest]:
            raise ValueError('output mismatch or extra files')
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    timing=r.elapsed(start)
    return dict(size=len(blob),sha=r.digest(blob),bytes=len(result),sha_out=r.digest(result),
                user=after.ru_utime-before.ru_utime,system=after.ru_stime-before.ru_stime,
                wall=timing['wall_s'],total_cpu=timing['cpu_s'],peak=after.ru_maxrss)


def collect(root,corpus):
    import discovery_check as dc
    import unified_payload
    t=r.clock()
    target=load_corpus(corpus)
    original=read(root/'pred/discovery.json')
    # The original cache record predates explicit control metadata.
    if 'trace' not in original:
        if original['rows'][0]['stream']!=unified_payload.MAIN:raise ValueError('cached control')
        original.update(trace=unified_payload.TRACE,main=unified_payload.MAIN)
    data=dict(original=original,output=r.digest(target),fixed=dc.FIXED,outside='unresolved',
              sample=read(root/'grid/screen.json'),full=read(root/'grid/full.json'),
              emulation=read(root/'combo11/emulation.json'),arithmetic=read(root/'range.json'))
    for name in ['prices','joint','widths','raw','windows']:
        data[name]=read(root/(name+'.json'))
    rows,top,prior,widths=dc.menu(data)
    for row in rows:
        dest=root/row['name']
        inner=checked(dest/'inner',row['inner'])
        blob=checked(dest/'candidate.run',row['sha'])
        start=len(blob)-row['main']-23977
        if (len(blob)!=row['total'] or r.digest(blob[start:-23977])!=row['stream']
            or blob[-row['z3']['profile']['tail']:]!=inner[-row['z3']['profile']['tail']:]
            or (dest/'payload').read_bytes()!=blob[row['loader']:]):
            raise ValueError('file accounting')
    dc.check(data,native=False)
    data['collection']=r.elapsed(t)
    data['proof']=dc.prove(data)
    save(root/'bounded.json',data)
    return data


def finish(root):
    import discovery_check as dc
    a=read(root/'bounded.json')
    a['native']={name:read(root/name/'verified.json') for name in ['combo11','cross']}
    top=dc.check(a)
    a['costs']=dc.costs(a)
    blob=checked(root/top['name']/'candidate.run',top['sha'])
    (root/'winner.run').write_bytes(blob)
    (root/'winner.run').chmod(0o700)
    save(root/'round18.json',a)
    print(json.dumps(dict(bytes=top['total'],sha=top['sha'],costs=a['costs']),indent=2))


def benchmark(cache,trace,corpus,root):
    import discovery_check as dc
    import discovery_layout, discovery_range, pred_discovery, window_bound
    target=load_corpus(corpus)
    root.mkdir(parents=True)
    grid.screen(root/'grid',cache)
    pred_discovery.demo(root/'pred',trace,root/'grid/f00/side.bin')
    price_all(root,cache)
    joint(root,cache)
    rows=read(root/'prices.json')['rows']+read(root/'joint.json')['rows']
    discovery_layout.measure(root,rows)
    top=min(rows,key=lambda x:x['total'])
    if top['sha']!=discovery_range.ELF:raise ValueError('new build needs independent verification')
    w=root/top['name']
    blob=checked(w/'candidate.run',top['sha'])
    inner,stats=unpack(blob,timeout=900)
    if inner!=(w/'inner').read_bytes():raise ValueError('emulated handoff')
    save(w/'emulation.json',stats)
    save(root/'range.json',discovery_range.demo(root,root/'grid/f30/forecast',w/'candidate.run'))
    save(root/'raw.json',byte_search(target,blob))
    save(root/'windows.json',window_bound.demo(root,target))
    collect(root,corpus)
    for name in ['combo11','cross']:
        v=replay((root/name/'candidate.run').read_bytes(),corpus)
        dc.check_native(v,next(row for row in rows if row['name']==name))
        save(root/name/'verified.json',v)
    finish(root)


def bounded(target,max_bytes,fuel,trials):
    """Prune the entire input region when the target itself gives a contradiction."""
    import window_bound, fallthrough
    if not 0<=max_bytes<=fallthrough.LIMIT or not 0<=len(target)<=fallthrough.LIMIT or min(fuel,trials)<0:
        raise ValueError('invalid bound')
    with tempfile.TemporaryDirectory() as tmp:
        audit=window_bound.demo(Path(tmp),target,max_bytes)
    lower=window_bound.storage(audit['counts'],fuel) if fuel else (max_bytes+1 if target else 0)
    if lower>max_bytes:
        return dict(profile=fallthrough.PROFILE,lower=lower,upper=None,fuel=fuel,examined=0,
                    excluded_through_bound=True,optimal=False,inventory=audit)
    out=fallthrough._enumerate(target,max_bytes,fuel,trials,None,lower)
    if out['upper'] is not None and out['upper']<lower:raise ValueError('contradictory evidence')
    out['inventory']=audit
    out['lower']=max(out['lower'],lower)
    out['optimal']=out['upper']==out['lower']
    return out


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    for cmd,names in [('prepare-discovery','stage15 previous cache'),
                      ('discover','cache trace corpus work'),('replay-discovery','image corpus'),
                      ('bound-calgary','corpus'),('bound-file','target')]:
        c=sub.add_parser(cmd)
        for name in names.split():c.add_argument(name,type=Path)
        if cmd.startswith('bound'):
            c.add_argument('--max-bytes',type=int,default=572971)
            c.add_argument('--fuel',type=int,default=140287)
            c.add_argument('--trials',type=int,default=65793)
    c=sub.add_parser('audit-discovery')
    c.add_argument('receipt',type=Path,nargs='?',default=HERE/'round18.json')
    c.add_argument('--image',type=Path)
    args=p.parse_args()
    if args.mode=='discover':
        return benchmark(*[q.resolve() for q in [args.cache,args.trace,args.corpus,args.work]])
    if args.mode=='prepare-discovery':
        result=prepare_cache(args.stage15,args.previous,args.cache.resolve())
    elif args.mode=='audit-discovery':
        import discovery_check as dc
        import elf_frontier
        data=read(args.receipt)
        row=dc.check(data)
        if data['costs']!=dc.costs(data):raise ValueError('timing totals')
        result=dict(name=row['name'],total=row['total'],sha=row['sha'],proof=dc.prove(data))
        if args.image:
            elf=checked(args.image,row['sha'])
            if elf_frontier.demo(elf)!=data['raw']['elf']:raise ValueError('ELF certificate')
            check=z3_semantics.audit(elf)
            if any(check[k]!=v for k,v in row['z3'].items() if k!='cpu_s'):raise ValueError('SMT')
            handoff,stats=unpack(elf,timeout=900)
            if r.digest(handoff)!=row['inner']:raise ValueError('handoff')
            result.update(emulation=stats)
    elif args.mode=='replay-discovery':
        result=replay(args.image.read_bytes(),args.corpus)
    else:
        target=load_corpus(args.corpus) if args.mode=='bound-calgary' else args.target.read_bytes()
        result=bounded(target,args.max_bytes,args.fuel,args.trials)
    print(json.dumps(result,indent=2))


if __name__=='__main__':cli()
