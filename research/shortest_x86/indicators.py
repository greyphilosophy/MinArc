"""Price causal calibration on the full heavyweight Calgary trace."""
import json, subprocess, tempfile
from pathlib import Path
import fusion,boot,carry
from fusion import r,HERE

def screen(w,trace,side):
    t=r.clock()
    w.mkdir(parents=True)
    data=trace.read_bytes()
    if r.digest(data)!=json.loads((HERE/'fusion.json').read_text())['predictions']:
        raise ValueError('teacher trace')
    if r.digest(side)!='b4893a908b05189a492c20b045236bf8bea7ae8f607adb6945c3f159ceec6125':
        raise ValueError('side')
    (w/'input').write_bytes(side[:4]+data)
    del data
    r.s.backend().tool(w,'g++','-O3','-ffp-contract=off',HERE/'indicators.cpp','-o','screen')
    setup=r.elapsed(t)
    rows=[]
    for mask in range(32):
        start=r.clock()
        with (w/'input').open('rb') as src:
            subprocess.run(['./screen',str(mask),str(mask)],cwd=w,stdin=src,check=True)
        stream=(w/str(mask)).read_bytes()
        rows.append(dict(mask=mask,main=len(stream),sha256=r.digest(stream),cost=r.elapsed(start)))
        print(mask,len(stream),flush=True)
    d=dict(rows=rows,setup=setup,total=r.elapsed(t))
    (w/'screen.json').write_text(json.dumps(d))
    return d

def extend(mod,size,constant=None):
    # Keep the side and page locations relative to the end. A single
    # linked reader object can then be reused for all variable-length streams.
    def adapt(code):
        dynamic=constant is None
        code=mod(code)
        code=r.once(code,'struct ExpertView: Expert {','''
#include "indicators.h"
struct ExpertView: Expert {
    Indicators layer{};
    unsigned selection() const { return '''+('packet[42583]' if dynamic else str(constant))+'''; }
    void learn(unsigned y) {
        layer.learn(y,selection());
        Expert::learn(y);
    }''')
        code=r.once(code,'return Expert::forecast(f);',
                    'return layer.forecast(Expert::forecast(f),fnu,selection());')
        code=r.once(code,f'bbStart=packet+{42583+size};','bbStart=packet_end-23977;')
        if dynamic:
            code=r.once(code,'cursor=42583; Der e;', 'cursor=42584; Der e;')
        return code
    return adapt

def prepare(w,corpus,cc,old):
    t=r.clock()
    target,main,mod,build,key,pic=fusion.setup(w,corpus,cc,old)
    if r.digest(main)!=json.loads((HERE/'fusion.json').read_text())['rows'][0]['main_sha256']:
        raise ValueError('teacher')
    # Verify that the captured decisions reproduce the whole reference
    # stream before trying alternative predictions.
    seed=bytes([0])+main
    inner,meta=build(seed,extend(mod,len(seed)))
    packet=(w/'0/payload').read_bytes()
    if packet[42583:-23977]!=seed or packet[-18275:]!=pic:
        raise ValueError('layout')
    (w/'fixed').write_bytes(packet[:42583]+packet[-23977:])
    masks=json.loads((HERE/'boot.json').read_text())
    masks=masks['rows'][masks['selected']-1]['masks']
    (w/'digits').write_bytes(boot.encode(masks))
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    tool=r.s.backend().tool
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    setup=dict(target=r.digest(target),main=r.digest(main),object=r.digest((w/'0/decoder.o').read_bytes()),
               fixed=r.digest((w/'fixed').read_bytes()),cost=r.elapsed(t))
    (w/'setup.json').write_text(json.dumps(setup))
    return setup

def wrap(w,inner,tail):
    tool=r.s.backend().tool
    masks=boot.expand((w/'digits').read_bytes())
    code_len=len(inner)-tail-4800
    front=r.normalize(inner[:code_len])+inner[code_len:code_len+4800]
    if not (w/'length').exists() or int((w/'length').read_text())!=len(front):
        boot.host(w,len(front))
        inc=(w/'masks.inc').read_text().replace('0.05f','0.1f')
        (w/'masks.inc').write_text(inc)
        tool(w,'gcc','-O3','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK','-I',w,'-I',HERE,
             '-ffp-contract=off',f'-DLENGTH={len(front)}','screen.c','-o','screen')
        (w/'length').write_text(str(len(front)))
    packed=boot.compress(w,front,masks)
    (w/'payload').write_bytes(packed+inner[-tail:])
    asm=r.once((HERE/'partition_loader.S').read_text(),'mov edx,558819',f'mov edx,{tail}')
    (w/'loader.S').write_text(r.once(asm,'alpha: .float 0.05','alpha: .float 0.1'))
    tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,loader.ld',
         f'-DLENGTH={len(front)}',f'-DFILTER_SIZE={code_len}',f'-DNDIGITS={len(boot.encode(masks))}',
         f'-DPACKED={len(packed)}','-DSPEED=1e-10','-DSMALL','loader.S','-o','packed')
    r.s.backend().strip_sections(w/'packed')
    elf=(w/'packed').read_bytes()
    if not elf.endswith(boot.encode(masks)+packed+inner[-tail:]):
        raise ValueError('loader layout')
    seen=subprocess.check_output(['./observe'],cwd=w,timeout=120)
    if seen!=inner:
        raise ValueError('changed handoff')
    return elf,len(packed)

def emit(w,stream,mask):
    import grammar
    t=r.clock()
    fixed=(w/'fixed').read_bytes()
    packet=fixed[:42583]+bytes([mask])+stream+fixed[42583:]
    inner,_=grammar.emit(w/'0',True,packet)
    if not inner.endswith(packet):
        raise ValueError('inner layout')
    tail=len(packet)-4800
    elf,packed=wrap(w,inner,tail)
    (w/f'candidate{mask}').write_bytes(elf)
    result=dict(mask=mask,main=len(stream),stream=r.digest(stream),selector=1,
                packed=packed,loader=len(elf)-packed-tail,inner=r.digest(inner),
                total=len(elf),digest=r.digest(elf),cost=r.elapsed(t))
    (w/f'price{mask}.json').write_text(json.dumps(result))
    return result

def specialize(w,corpus,cc,old,stream,mask,digits):
    t=r.clock()
    target,main,mod,build,key,pic=fusion.setup(w,corpus,cc,old)
    if not mask and stream!=main:
        raise ValueError('control')
    inner,meta=build(stream,extend(mod,len(stream),mask) if mask else mod)
    if not mask and r.digest(inner)!=json.loads((HERE/'fusion.json').read_text())['rows'][0]['inner']:
        raise ValueError('inner control drift')
    (w/'digits').write_bytes(digits)
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    r.s.backend().tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    tail=37783+len(stream)+5702+18275
    image,packed=wrap(w,inner,tail)
    cost=r.elapsed(t)
    return dict(mask=mask,main=len(stream),stream=r.digest(stream),selector=0,
                packed=packed,loader=len(image)-packed-tail,inner=r.digest(inner),
                total=len(image),digest=r.digest(image),cost=cost)

def check_reference(w,original,corpus):
    from partition_boot import INNER,REFERENCE
    start=r.clock()
    w.mkdir(parents=True)
    audit=json.loads((HERE/'partition.json').read_text())
    proof=audit['transfer']
    row=proof['rows'][proof['index']]
    saved=json.loads((HERE/'partition_reference.json').read_text())
    target=dict(r.cases(corpus))['calgary-solid']
    image=original.read_bytes()
    if (r.digest(image)!='de1b71f315efc810bfba875dba9718213b50c7a5ede246fc95c1f5061191157f'
        or row['digest']!=r.digest(image) or len(image)!=row['total']
        or proof['inner']!=INNER or saved['winner']!=REFERENCE or proof['source']!=REFERENCE
        or saved['output']!=r.digest(target) or proof['output']!=saved['output']):
        raise ValueError('reference binding')
    (w/'digits').write_bytes(image[986:1086])
    (w/'payload').write_bytes(image[1086:])
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    (w/'code.S').write_text(r.once((HERE/'partition_loader.S').read_text(),
                                  'alpha: .float 0.05','alpha: .float 0.1'))
    tool=r.s.backend().tool
    tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,loader.ld',
         '-DLENGTH=29544','-DFILTER_SIZE=24744','-DNDIGITS=100','-DPACKED=12915',
         '-DSPEED=1e-10','-DSMALL','code.S','-o','packed')
    r.s.backend().strip_sections(w/'packed')
    if (w/'packed').read_bytes()!=image:
        raise ValueError('rebuild mismatch')
    tool(w,'gcc','-O2',HERE/'handoff.c','-o','observe')
    seen=subprocess.check_output(['./observe'],cwd=w,timeout=90)
    if r.digest(seen)!=INNER:
        raise ValueError('handoff mismatch')
    return dict(total=len(image),digest=r.digest(image),inner=INNER,output=r.digest(target),
                size=len(target),prior=REFERENCE,prior_cpu=saved['native']['cpu'],
                scope='handoff and trusted replay assuming successful equivalent launch',
                cost=r.elapsed(start))

FILES=('Indicators.lean','indicators.cpp','indicators.h','indicators.py','expert.h',
       'partition_loader.S','partition_reference.json','partition.json','fusion.py',
       'fusion.json','grammar.py','boot.py','frontier.py','prefix.c','handoff.c',
       'pasqda/recode.cpp','pasqda/validate.cpp','../calgary.sha256')
def fingerprints():
    return {n:r.digest((HERE/n).read_bytes()) for n in FILES}

def menus(report):
    from partition_boot import INNER,REFERENCE
    source=report['reference']
    teacher=json.loads((HERE/'fusion.json').read_text())
    prior=json.loads((HERE/'partition.json').read_text())['transfer']
    selected=prior['rows'][prior['index']]
    if (source['total']!=selected['total'] or source['digest']!=selected['digest']
        or source['prior']!=REFERENCE or source['inner']!=INNER
        or source['output']!=prior['output'] or source['size']!=3141622
        or report['setup']['target']!=source['output']):
        raise ValueError('wrong replay')
    raw=report['screen']['rows']
    rows=report['dynamic']
    fixed=report['special']
    if ([a['mask'] for a in raw]!=list(range(32)) or
        [a['mask'] for a in rows]!=list(range(32)) or
        [a['mask'] for a in fixed]!=[0,min(range(1,32),key=lambda i:raw[i]['main'])]):
        raise ValueError('incomplete menu')
    if (raw[0]['sha256']!=teacher['rows'][0]['main_sha256']
        or raw[0]['sha256']!=report['setup']['main']
        or fixed[0]['inner']!=teacher['rows'][0]['inner']):
        raise ValueError('wrong teacher')
    for i,a in enumerate(rows+fixed):
        record=raw[a['mask']]
        if (a['main']!=record['main'] or a['stream']!=record['sha256']
            or a['selector']!=int(i<32) or a['loader']!=1091
            or a['total']!=a['loader']+a['packed']+37783+a['selector']+a['main']+5702+18275):
            raise ValueError('invalid price or trace')
    return {'stream':[a['main'] for a in raw],
            'dynamic':[a['total'] for a in rows],
            'portfolio':[source['total']]+[a['total'] for a in rows+fixed]}

def prove(report):
    costs=menus(report)
    code=(HERE/'Indicators.lean').read_text()
    for name,prices in costs.items():
        code+=f'''
def {name}Costs : List Nat := {prices}
theorem {name}Minimum : {min(prices)} ∈ {name}Costs ∧ ∀ n ∈ {name}Costs, {min(prices)} ≤ n :=
  Indicators.minimum _ _ (by decide)
'''
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'Benchmark.lean'
        src.write_text(code)
        subprocess.run(['lean','-DwarningAsError=true',src],check=True)
    return dict(sha256=r.digest(code.encode()),minima={k:min(v) for k,v in costs.items()},
                index=costs['portfolio'].index(min(costs['portfolio'])))

def finish(reference,screened,setup,rows,special):
    t=r.clock()
    report=dict(sources=fingerprints(),reference=reference,screen=screened,setup=setup,
                dynamic=rows,special=special)
    report['proof']=prove(report)
    report['validation']=r.elapsed(t)
    stages=[reference['cost'],screened['total'],setup['cost'],report['validation']]
    stages.extend(v['cost'] for v in rows+special)
    report['cpu_s']=round(sum(v['cpu_s'] for v in stages),6)
    report['stage_wall_s']=round(sum(v['wall_s'] for v in stages),6)
    return report

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',nargs=6,type=Path,
                   metavar=('NEW_DIR','CALGARY','CC580','ROUND10','PREDICTIONS','REFERENCE'))
    args=p.parse_args()
    if not args.run:
        d=json.loads((HERE/'indicators.json').read_text())
        if d['sources']!=fingerprints() or prove(d)!=d['proof']:
            raise ValueError('source or price drift')
        print(d['proof'])
        return
    root,corpus,cc,old,trace,incumbent=[v.resolve() for v in args.run]
    root.mkdir()
    reference=check_reference(root/'reference',incumbent,corpus)
    w=root/'build'
    setup=prepare(w,corpus,cc,old)
    scored=screen(root/'s',trace,(w/'side.bin').read_bytes())
    rows=[]
    for v in scored['rows']:
        m=v['mask']
        rows.append(emit(w,(root/'s'/str(m)).read_bytes(),m))
    best=min(range(1,32),key=lambda i:rows[i]['main'])
    special=[specialize(root/f'special{i}',corpus,cc,old,(root/'s'/str(i)).read_bytes(),
                        i,(w/'digits').read_bytes()) for i in (0,best)]
    d=finish(reference,scored,setup,rows,special)
    index=d['proof']['index']
    choices=[root/'reference/packed']+[w/f'candidate{i}' for i in range(32)]
    choices.extend(root/f'special{i}/packed' for i in (0,best))
    blob=choices[index].read_bytes()
    if r.digest(blob)!=([reference]+rows+special)[index]['digest']:
        raise ValueError('changed winner')
    if index:
        # Changed predictions must not inherit the original replay.
        t=r.clock()
        out=subprocess.check_output(['./'+choices[index].name],cwd=choices[index].parent,
                                    env={},timeout=14400)
        if out!=dict(r.cases(corpus))['calgary-solid']:
            raise ValueError('output mismatch')
        d['replay']=r.elapsed(t)
        d['cpu_s']+=d['replay']['cpu_s']
        d['stage_wall_s']+=d['replay']['wall_s']
    (root/'indicators.json').write_text(json.dumps(d,indent=2)+'\n')
    r.s.write(root/'winner.run',blob)
    print(d['proof'])

if __name__=='__main__':
    main()
