"""Bounded searches using the frozen MinArc fusion teacher."""
import json, subprocess
from pathlib import Path
import fusion
from fusion import r,HERE

def screen(w, trace, side):
    w.mkdir(exist_ok=False,parents=True)
    start=r.clock()
    digest=json.loads((HERE/'fusion.json').read_text())['predictions']
    if r.digest(trace.read_bytes())!=digest:
        raise ValueError('trace')
    if r.digest(side)!='b4893a908b05189a492c20b045236bf8bea7ae8f607adb6945c3f159ceec6125':
        raise ValueError('side')
    with (w/'input').open('wb') as fp:
        fp.write(side[:4])
        fp.write(trace.read_bytes())
    subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off',HERE/'parsons.cpp','-o',w/'screen'],check=True)
    setup=r.elapsed(start)
    rows=[]
    for mask in range(32):
        t=r.clock()
        path=w/f'm{mask}'
        with (w/'input').open('rb') as fp:
            subprocess.run([w/'screen',str(mask),path],stdin=fp,check=True)
        rows.append(dict(mask=mask,main=path.stat().st_size,sha256=r.digest(path.read_bytes()),time=r.elapsed(t)))
        print(mask,rows[-1]['main'],flush=True)
    report=dict(setup=setup,trace=digest,rows=rows,total=r.elapsed(start))
    (w/'screen.json').write_text(json.dumps(report))
    return report

def extend(mod,mask):
    if not mask:
        return mod
    def adapt(code):
        code=r.once(mod(code),'struct ExpertView: Expert {',f'''
#include "parsons.h"
struct ExpertView: Expert {{
    Parsons<{mask}> learner{{}};
    void learn(unsigned y) {{
        learner.learn(y);
        Expert::learn(y);
    }}''')
        return r.once(code,'return Expert::forecast(f);',
                      'return learner.forecast(Expert::forecast(f),fnu);')
    return adapt

def compiled(w,packet,inner):
    import lzma, tempfile
    # One tar.xz for build inputs and a separate uncompressed data file.
    flags=('-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 '
           '-fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv '
           '-nostdlib -ffreestanding -static -fno-stack-protector '
           '-fno-asynchronous-unwind-tables -fno-exceptions -fno-rtti -fno-pie -no-pie')
    t=r.clock()
    src=subprocess.check_output(['g++','-I',w,'-I',HERE,*flags.split(),'-E','-P','decoder.cpp'],cwd=w/'0')
    script=f'''set -e
g++ {flags} -c d.cpp -o d.o
gcc -c packet.S -o p.o
ld --build-id=none -T image.ld d.o p.o -o image
'''
    parts={'d.cpp':src,'packet.S':(w/'0/packet.S').read_bytes(),
           'image.ld':(w/'0/image.ld').read_bytes(),'build':script.encode()}
    import tarfile, io
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w') as archive:
        for name,data in parts.items():
            info=tarfile.TarInfo(name)
            info.size=len(data)
            archive.addfile(info,io.BytesIO(data))
    archive=lzma.compress(buf.getvalue())
    package=w/'compiler'
    package.mkdir()
    (package/'d.tar.xz').write_bytes(archive)
    (package/'payload').write_bytes(packet)
    encode=r.elapsed(t)
    t=r.clock()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for name in parts:
                (root/name).write_bytes(tar.extractfile(name).read())
        (root/'payload').write_bytes(packet)
        subprocess.run(['sh','build'],cwd=root,check=True)
        # Compare the loadable images after removing the section table.
        raw=(root/'image').stat().st_size
        r.s.backend().strip_sections(root/'image')
        if (root/'image').read_bytes()!=inner:
            raise ValueError('compiler drift')
    overhead=len('d.tar.xzpayload')+8
    return dict(archive=len(archive),payload=len(packet),overhead=overhead,
                total=len(archive)+len(packet)+overhead,elf=raw,
                encode=encode,compile=r.elapsed(t),source=r.digest(archive))

def materialize(w,corpus,archive,incumbent,mask,stream=None):
    import boot,carry
    t=r.clock()
    w.mkdir(parents=True)
    target,main,mod,build,key,pic=fusion.setup(w,corpus,archive,incumbent)
    if mask==0 and stream is not None and main!=stream:
        raise ValueError('baseline drift')
    setup=r.elapsed(t)
    stream=main if stream is None else stream
    inner,meta=build(stream,extend(mod,mask))
    packet=(w/'0/payload').read_bytes()
    compiled_price=compiled(w,packet,inner)
    b=json.loads((HERE/'boot.json').read_text())
    masks=b['rows'][b['selected']-1]['masks']
    tail=len(packet)-4800
    front=r.normalize(inner[:-tail-4800])+inner[-tail-4800:-tail]
    start=r.clock()
    boot.host(w,len(front))
    packed=boot.compress(w,front,masks)
    def rebuild(root):
        return boot.build(root,inner,packed,tail,masks=masks)
    image=rebuild(w)
    price=r.elapsed(start)
    proof=carry.certify(w/'receipts',image,inner,'stdout',rebuild)
    if not mask and (len(image)!=573115 or proof['certificate']['action']!='carry'):
        raise ValueError('control mismatch')
    report=dict(mask=mask,meta=meta,compiler=compiled_price,standalone=len(image),
                loader=len(image)-tail-len(packed),packed=len(packed),tail=tail,
                proof=proof,setup=setup,price=price,total=r.elapsed(t))
    (w/'result.json').write_text(json.dumps(report))
    return report

def audit(archive, zpaq, corpus):
    import tempfile,zipfile
    t=r.clock()
    if r.digest(archive.read_bytes())!='61ba916a54585498b08d2a7b650fa11377e26f3e886298403ffc59bc2b450610':
        raise ValueError('expected calgary_561481.zip')
    with zipfile.ZipFile(archive) as z:
        data=z.read('a')
        source=z.read('d.zpaq')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'d.zpaq').write_bytes(source)
        subprocess.run([zpaq,'x','d.zpaq','-threads','1'],cwd=d,check=True)
        cpp=(d/'d.cpp').read_bytes()
        if r.digest(cpp)!='2bb734dde4ceae1eef4c047c9a817f7c0a555c7b036b6ca26b4b3a7461facb60':
            raise ValueError('source')
    # Direct transcription of the final reader loop and FI in the pinned source.
    files=[[] for _ in range(5)]
    offset=group=0
    for _ in range(14):
        v=int.from_bytes(data[offset:offset+3],'little')
        group+=v&1
        end=data.index(0,offset+3)
        name=data[offset+3:end].decode()
        if (corpus/name).stat().st_size!=v>>1:
            raise ValueError('corpus length')
        files[group].append(name)
        offset=end+1
    sizes=[int.from_bytes(data[i:i+3],'little') for i in range(offset,offset+12,3)]
    sizes.append(len(data)-offset-12-sum(sizes))
    moved=sum(i%12432%5576<200 and i>>8!=384 for i in range(102400))
    overhead=len('ad.zpaq')+8
    return dict(source_bytes=len(cpp),source_archive=len(source),payload=len(data),
                overhead=overhead,price=len(data)+len(source)+overhead,
                files=files,sizes=sizes,header=offset+12,geo_to_obj1=moved,
                source=r.digest(cpp),data=r.digest(data),zip_bytes=archive.stat().st_size,
                timing=r.elapsed(t))

def shortlist(rows):
    if [v['mask'] for v in rows]!=list(range(32)):
        raise ValueError('incomplete mask search')
    winner=min(rows,key=lambda v:v['main'])['mask']
    return sorted({0,2,3,12,14,31,winner})

def validate(d):
    rows=d['screen']['rows']
    masks=shortlist(rows)
    if [b['mask'] for b in d['builds']]!=masks:
        raise ValueError('missing finalist')
    baseline=json.loads((HERE/'fusion.json').read_text())
    if (d['screen']['trace']!=baseline['predictions'] or
        rows[0]['sha256']!=baseline['rows'][0]['main_sha256']):
        raise ValueError('control')
    ref=d['audit']
    if (sum(ref['sizes'])+ref['header']!=ref['payload'] or
        ref['payload']+ref['source_archive']+ref['overhead']!=561481):
        raise ValueError('Parsons price')
    for b in d['builds']:
        m,c,p=b['meta'],b['compiler'],b['proof']['certificate']
        if (m['main']!=rows[b['mask']]['main'] or
            m['geo']+m['main']+5702+m['pic']!=b['tail'] or
            b['tail']+b['packed']+b['loader']!=b['standalone'] or
            c['payload']!=b['tail']+4800 or
            c['total']!=c['archive']+c['payload']+c['overhead'] or
            p['outer_bytes']!=b['standalone'] or p['binding']['inner']!=m['inner'] or
            p['action']!=('conditional' if b['mask'] else 'carry')):
            raise ValueError('inconsistent evidence')
    control=d['builds'][0]
    replay=json.loads((HERE/'boot.json').read_text())
    if (control['proof']['certificate']['binding']['outer']!=replay['image'] or
        control['proof']['certificate']['binding']['target']!=replay['output']):
        raise ValueError('replay target changed')
    return min([b for b in d['builds'] if b['proof']['certificate']['action']=='carry'],
               key=lambda b:b['standalone'])['mask']

def prove(d):
    import tempfile
    t=r.clock()
    validate(d)
    code=(HERE/'Parsons.lean').read_text()
    for name,prices in [('main',[v['main'] for v in d['screen']['rows']]),
                        ('elf',[b['standalone'] for b in d['builds']]),
                        ('compiler',[b['compiler']['total'] for b in d['builds']])]:
        code+=f'''
def {name}Prices : List Nat := {prices}
theorem {name}Least : {min(prices)} ∈ {name}Prices ∧
    (∀ x ∈ {name}Prices, {min(prices)} ≤ x) := by decide
'''
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'Check.lean'
        path.write_text(code)
        subprocess.run(['lean','-DwarningAsError=true',path],check=True)
    return dict(sha256=r.digest(code.encode()),timing=r.elapsed(t))

def finish(audit_report,screen_report,builds):
    result=dict(audit=audit_report,screen=screen_report,builds=builds)
    result['implementation']={name:r.digest((HERE/name).read_bytes()) for name in
        ['parsons.cpp','parsons.h','parsons.py','Parsons.lean','fusion.py','boot.py',
         'carry.py','pasqda/recode.cpp','pasqda/validate.cpp']}
    result['selected']=validate(result)
    result['proof']=prove(result)
    phases=[audit_report['timing'],screen_report['total'],result['proof']['timing']]
    phases.extend(b['total'] for b in builds)
    result['cpu_s']=round(sum(p['cpu_s'] for p in phases),6)
    result['stage_wall_s']=round(sum(p['wall_s'] for p in phases),6)
    return result

def main():
    import argparse,zipfile
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',nargs=7,type=Path,metavar=('NEW_DIR','CALGARY','CC580',
                   'ROUND10','PREDICTIONS','PARSONS_ZIP','ZPAQ'))
    args=p.parse_args()
    if not args.run:
        result=json.loads((HERE/'parsons.json').read_text())
        for name,sha in result['implementation'].items():
            if r.digest((HERE/name).read_bytes())!=sha:
                raise ValueError('implementation drift')
        if prove(result)['sha256']!=result['proof']['sha256']:
            raise ValueError('proof drift')
        print('checked measured prices')
        return
    root,corpus,cc,old,trace,parsons,zpaq=[p.resolve() for p in args.run]
    root.mkdir()
    ref=audit(parsons,zpaq,corpus)
    if r.digest(cc.read_bytes())!='4f70178755fbb2cc7277e4eb590a5b4bfec5c9c924966d70df7727ab0319dab9':
        raise ValueError('cc580')
    with zipfile.ZipFile(cc) as z:
        side=z.read('c.dat')[-5702:]
    scores=screen(root/'run',trace,side)
    builds=[]
    for m in shortlist(scores['rows']):
        stream=(root/'run'/f'm{m}').read_bytes()
        if r.digest(stream)!=scores['rows'][m]['sha256']:
            raise ValueError('stream drift')
        builds.append(materialize(root/f'build{m}',corpus,cc,old,m,stream))
    result=finish(ref,scores,builds)
    (root/'parsons.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
