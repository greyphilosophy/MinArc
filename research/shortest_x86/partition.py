"""Full Calgary partition search and compact prefix portfolio."""
from pathlib import Path
import json,subprocess
from partition_boot import HERE,r,tune,verify,GRID,WIDTHS,EXTRA,INNER,REFERENCE,transfer

def discover(geo):
    # Rank repeat distances, then test two lane widths at each winning lag.
    scores={s:sum(a==b for a,b in zip(geo,geo[s:]))
            for s in [4,8,16,32,64,128,200,216,256,328,400,512,1024]}
    return sorted(scores,key=lambda s:-scores[s])[:2],scores

def recipes(strides):
    cuts=[(0,1,0),(1,1,0)]
    for s in strides:
        for w in (1,s//2):
            cuts.append((2,s,w))
    for mode,s,w in cuts:
        for context in [0,1]:
            for delta in range(1+bool(mode)):
                for share in range(1+bool(mode)):
                    yield (mode,s,w,context,delta,share)

def fields(row):
    mode,stride,width,order,delta,share=row
    return bytes([mode,order,delta,share])+stride.to_bytes(2,'little')+width.to_bytes(2,'little')

def partitions(w,corpus):
    start=r.clock()
    w.mkdir(parents=True)
    target=dict(r.cases(corpus))['calgary-solid']
    strides,scores=discover((corpus/'geo').read_bytes())
    tool=r.s.backend().tool
    base=r.s.backend().BASE
    tiers=[]
    for vote in (0,1):
        t=r.clock()
        flags=['-mpopcnt']+(['-DVOTE'] if vote else [])
        tool(w,'g++','-O3','-DENCODE',*flags,HERE/'partition.cpp','-o','host')
        tool(w,'g++','-Oz','-std=c++17','-ffreestanding','-fno-exceptions','-fno-rtti',
             '-fno-stack-protector','-fno-asynchronous-unwind-tables','-fno-pie',
             *flags,'-c',HERE/'partition.cpp','-o',f'd{vote}.o')
        if not vote:
            fixed=tool(w,'./host','f',data=target)
        page=tool(w,'./host','p',data=target)
        tiers.append((page,dict(vote=vote,page=len(page),page_sha=r.digest(page),cost=r.elapsed(t))))
        print('page',vote,len(page),flush=True)
    setup=r.elapsed(start)
    def link(vote,packet):
        (w/'payload').write_bytes(packet)
        tool(w,'gcc','-c',base/'packet.S','-o','packet.o')
        tool(w,'ld','--build-id=none','-T',base/'image.ld',f'd{vote}.o','packet.o','-o','run')
        r.s.backend().strip_sections(w/'run')
        image=(w/'run').read_bytes()
        if not image.endswith(packet):
            raise ValueError('ELF layout')
        return image
    rows=[]
    winners=[None,None]
    for cfg in recipes(strides):
        t=r.clock()
        raw=fields(cfg)
        a,b=[tool(w,'./host',k,data=target+raw) for k in ('a','b')]
        header=raw+b''.join(len(p).to_bytes(3,'little') for p in (fixed,a,b))
        costs=[]
        for page,tier in tiers:
            v=tier['vote']
            packet=header+fixed+a+b+page
            if 'reader' not in tier:
                tier['reader']=len(link(v,packet))-len(packet)
            total=len(packet)+tier['reader']
            costs.append(total)
            if winners[v] is None or total<winners[v][0]:
                winners[v]=(total,len(rows),packet)
        rows.append(dict(cfg=cfg,streams=[len(a),len(b)],totals=costs,encode=r.elapsed(t)))
        print(cfg,costs,flush=True)
    for v,(total,index,packet) in enumerate(winners):
        t=r.clock()
        image=link(v,packet)
        if len(image)!=total:
            raise ValueError('unaccounted overhead')
        build=r.elapsed(t)
        t=r.clock()
        out=subprocess.check_output(['./run'],cwd=w,env={},timeout=300)
        elapsed=r.elapsed(t)
        if out!=target:
            raise ValueError('Calgary reconstruction failed',v)
        (w/f'best{v}').write_bytes(image)
        tiers[v][1].update(index=index,total=total,elf=r.digest(image),build=build,
                           decode=elapsed,output=r.digest(out))
    report=dict(scores=scores,strides=strides,fixed=len(fixed),header=17,setup=setup,
                rows=rows,tiers=[t for _,t in tiers],total=r.elapsed(start))
    (w/'partition.json').write_text(json.dumps(report))
    return report


FILES=('Partition.lean','partition.cpp','partition.py','partition_boot.py',
       'partition_loader.S','partition_reference.json','compact.S','carry.py',
       'Carry.lean','boot.py','handoff.c','prefix.c','../../core/sfx/model.h',
       '../../core/sfx/raster.h','../../core/sfx/write.h','../../core/sfx/packet.S',
       '../../core/sfx/image.ld','../calgary.sha256')

def prices(report):
    p,b,x=report['partition'],report['compact'],report['transfer']
    ref=json.loads((HERE/'partition_reference.json').read_text())
    target=ref['output']
    if (ref['winner']!=REFERENCE or x['source']!=REFERENCE or x['inner']!=INNER or
        x['output']!=target or b['binding']['target']!=target or
        b['binding']['inner']!=b['inner'] or b['binding']['outer']!=b['rows'][b['index']]['digest']):
        raise ValueError('replay')
    ranked=sorted(map(int,p['scores']),key=lambda s:-p['scores'][str(s)] if str(s) in p['scores'] else -p['scores'][s])
    if p['strides']!=ranked[:2]:
        raise ValueError('stride ranking')
    if ([tuple(row['cfg']) for row in p['rows']]!=list(recipes(p['strides'])) or
        p['header']!=17 or len(p['rows'])!=42 or len(p['tiers'])!=2):
        raise ValueError('partition menu')
    all_prices=[]
    for i,t in enumerate(p['tiers']):
        for row in p['rows']:
            price=p['fixed']+sum(row['streams'])+t['page']+p['header']+t['reader']
            if price!=row['totals'][i]:
                raise ValueError('packet')
            all_prices.append(price)
        group=all_prices[-42:]
        if (t['vote']!=i or t['output']!=target or
            group.index(min(group))!=t['index'] or t['total']!=min(group)):
            raise ValueError('partition result')
    if ([(v['width'],tuple(v['params'])) for v in b['rows']]!=
        [(k,c) for k in WIDTHS for c in GRID] or
        [tuple(v['params']) for v in x['rows']]!=EXTRA):
        raise ValueError('prefix menu')
    if x['rows'][EXTRA.index((.014,.05,9e-11))]['digest']!=REFERENCE:
        raise ValueError('reference')
    for stage,tail in [(b,558950),(x,558819)]:
        group=[]
        for v in stage['rows']:
            loader=1086 if stage is x else {1:1222,25:1282,200:1276}[v['width']]
            if v['packed']+tail+loader!=v['total']:
                raise ValueError(('loader',v['total']-v['packed']-tail))
            group.append(v['total'])
        if stage['index']!=group.index(min(group)):
            raise ValueError('minimum')
        all_prices.extend(group)
    return all_prices

def certify(report):
    import tempfile
    start=r.clock()
    values=prices(report)
    code=(HERE/'Partition.lean').read_text()
    code+='\nset_option maxRecDepth 4096\nset_option maxHeartbeats 2000000\n'
    for name,xs in [('splitSet',values[:84]),('prefixSet',values[84:165]),
                    ('transferSet',values[165:]),('portfolio',values)]:
        code+=f'''
def {name} : List Nat := {xs}
theorem {name}Minimum : {min(xs)} ∈ {name} ∧ ∀ n ∈ {name}, {min(xs)} ≤ n :=
  Partition.least _ _ (by decide)
'''
    with tempfile.TemporaryDirectory() as root:
        file=Path(root)/'Receipt.lean'
        file.write_text(code)
        subprocess.run(['lean','-DwarningAsError=true',file],check=True)
    return dict(minimum=min(values),candidates=len(values),index=values.index(min(values)),
                digest=r.digest(code.encode()),cost=r.elapsed(start))

def finish(p,b,x):
    start=r.clock()
    result=dict(partition=p,compact=b,transfer=x,
                sources={n:r.digest((HERE/n).read_bytes()) for n in FILES})
    result['certificate']=certify(result)
    result['finalize']=r.elapsed(start)
    costs=[p['total'],b['search'],b['verification'],x['total'],result['finalize']]
    result['cpu_s']=round(sum(t['cpu_s'] for t in costs),6)
    result['stage_wall_s']=round(sum(t['wall_s'] for t in costs),6)
    return result

def main():
    import argparse,shutil
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',nargs=4,type=Path,metavar=('NEW_DIR','CALGARY','ROUND10_INNER','DEQUANT_ELF'))
    args=parser.parse_args()
    if not args.run:
        report=json.loads((HERE/'partition.json').read_text())
        if report['sources']!={n:r.digest((HERE/n).read_bytes()) for n in FILES}:
            raise ValueError('source drift')
        fresh=certify(report)
        if any(v!=report['certificate'][k] for k,v in fresh.items() if k!='cost'):
            raise ValueError('certificate drift')
        print(fresh)
        return
    root,corpus,path,ref=[p.resolve() for p in args.run]
    root.mkdir()
    p=partitions(root/'data',corpus)
    b=verify(root/'search',path,tune(root/'search',path))
    x=transfer(root/'extra',ref,corpus)
    result=finish(p,b,x)
    i=result['certificate']['index']
    src=(root/'data'/f'best{i//42}' if i<84 else root/'search'/f'elf{i-84}' if i<165
         else root/'extra'/'winner.run')
    shutil.copyfile(src,root/'winner.run')
    (root/'winner.run').chmod(0o700)
    (root/'partition.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['certificate'])

if __name__=='__main__':
    main()
