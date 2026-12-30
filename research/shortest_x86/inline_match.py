"""Reprice the adaptive mixer with continuation evidence from matchm."""
from approximate import (HERE,r,rel,prev,f,selected,receipt,N,SAMPLE,BOOT,MASKS,
                         prepare,boot,OLD)
import json,sys,subprocess,shutil
from pathlib import Path

def setup(w,archive,corpus,old,signals):
    start=r.clock()
    prepare(w,archive,corpus,old)
    signals=signals.resolve()
    if r.digest(signals.read_bytes())!='c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b':
        raise ValueError('teacher')
    (w/'signals').symlink_to(signals)
    defs=(w/'base/0/decoder.cpp').read_text().split('#define INPUTS ')[1].split('#include "expert.h"')[0]
    (w/'recipe.h').write_text('#define INPUTS '+defs)
    (w/'setup.json').write_text(json.dumps(r.elapsed(start)))
    t=r.clock()
    subprocess.run(['g++','-O3','-include','recipe.h','-DLOG_PPM',HERE/'experts.cpp','-o','control'],cwd=w,check=True)
    with signals.open('rb') as data:
        subprocess.run(['./control'],stdin=data,cwd=w,check=True)
    result=dict(main=r.digest((w/'trial.bin').read_bytes()),levels=r.digest((w/'levels').read_bytes()),timing=r.elapsed(t))
    (w/'control.json').write_text(json.dumps(result))
    print(result)

def integrate(src,key=None):
    if key:
        defs=('#define INLINE_MATCH\n#define MATCH_NEXT %d\n#define MATCH_MIN %d\n#define MATCH_GAIN %d\n'%tuple(key))
        src=r.once(src,'int h,ptr,len,res;',defs+'int h,ptr,len,res;')
    src=r.once(src,'h=(h*7976+b1+1)','''resume=MATCH_NEXT && (res&65535)>=MATCH_MIN && ptr>0 && ptr+1<pos
       && b1!=buf[ptr] ? ptr+1 : 0;
h=(h*7976+b1+1)''')
    src=r.once(src,'int h,ptr,len,res;','int resume;\nint h,ptr,len,res;')
    return r.once(src,'cm.mix(m);\nreturn res;', 'cm.mix(m);\n'+(HERE/'inline_predict.inc').read_text()+'return res;')

def compile_host(w):
    src=(w/'base/0/decoder.cpp').read_text()
    part=src[src.index('class Buf{'):src.index('class Ilog{')]
    part+=integrate(src[src.index('int h,ptr,len,res;'):src.index('void picm(')])
    (w/'match.inc').write_text(part)
    subprocess.run(['g++','-O3','-fwrapv','-I',w,HERE/'inline_host.cpp','-o','host'],cwd=w,check=True)

def run(w,n,key,decode=0):
    t=r.clock()
    with (w/'signals').open('rb') as data:
        out=subprocess.check_output(['./host',str(n),str(decode),*map(str,key)],cwd=w,stdin=data,text=True)
    votes,hits,bits=out.split()
    main=(w/'main').read_bytes()
    return dict(key=key,votes=int(votes),hits=int(hits),bits=float(bits),main=len(main),payload=r.digest(main),timing=r.elapsed(t))

def screen(w):
    t=r.clock()
    compile_host(w)
    control=rel.load(w,'control')
    if control['main']!=selected(receipt(14))['payload'] or r.digest((w/'levels').read_bytes())!=control['levels']:
        raise ValueError('control mismatch')
    rows=[run(w,SAMPLE,key) for key in [[0,2,0]]+[[a,b,c] for a in range(2) for b in (2,6) for c in (1,4,8)]]
    best=min(rows[1:],key=lambda x:x['bits'])
    (w/'screen.json').write_text(json.dumps(dict(rows=rows,timing=r.elapsed(t),best=best['key'])))
    print(best,flush=True)
    for i,key in enumerate([rows[0]['key'],best['key']]):
        row=run(w,N,key)
        if not i and row['payload']!=control['main']:raise ValueError('zero-gain drift')
        dec=run(w,N,key,1)
        row['decode']=dec.pop('timing')
        if dict(dec,timing=row['timing'],decode=row['decode'])!=row:raise ValueError('decode drift')
        (w/f'main{i}').write_bytes((w/'main').read_bytes())
        (w/f'row{i}.json').write_text(json.dumps(row))
        print(row,flush=True)

def price(root,i):
    t=r.clock()
    row=rel.load(root,f'row{i}')
    w=root/f'case{i}'
    w.mkdir(exist_ok=True)
    for name in ['b','c','c.dat','side.bin']:
        shutil.copy(root/name,w/name)
    main=(root/f'main{i}').read_bytes()
    if r.digest(main)!=row['payload']:raise ValueError('payload')
    patch=selected(receipt(4))['key']
    mod=f.patch_adapter(f.signal_reader(rel.RECIPE),patch)
    blob,meta=f.build(w,(root/'d.c').read_text(),main,
        lambda src:integrate(mod(src),row['key']) if i else mod(src),
        pic=(root/'pic').read_bytes(),geo=(root/'geo').read_bytes(),
        spatial=f.patch_view(patch),geo_defs=f.numeric(w,selected(receipt(6))['key']),
        flags=prev.OLD['flags'])
    tail=len(main)+61760
    head=blob[:-tail]
    boot.host(w,len(head))
    packed=boot.compress(w,r.normalize(head[:-4800])+head[-4800:],MASKS)
    image=boot.build(w,blob,packed,tail,masks=MASKS)
    if not i and r.digest(image)!=BOOT['image']:raise ValueError('ELF control')
    (w/'candidate').write_bytes(image)
    row.update(inner=meta['inner'],packed=len(packed),loader=len(image)-tail-len(packed),
               total=len(image),sha256=r.digest(image),build=r.elapsed(t))
    (root/f'price{i}.json').write_text(json.dumps(row))
    print(row,flush=True)

def certificate(a):
    import approximate
    source=approximate.certificate(receipt(14))
    source+='\n'+(HERE/'InlineMatch.lean').read_text().removeprefix('import Std')
    rows=a['rows']
    n=selected(a)['total']
    entries=','.join(f"⟨{i},{x['main']},37783,18275,{x['packed']},{x['loader']},{x['total']}⟩"
                     for i,x in enumerate(rows))
    source+=f"""
def rows15 : List Frontier.Row := [{entries}]
theorem check15 : Frontier.check rows15 2 {a['index']} {n} 573115 = true := by decide
theorem measured15 : Frontier.Minimum (Frontier.admissible 2 rows15) {n} :=
  (Frontier.minimum rows15 _ _ _ _ check15).2
def prices15 := prices14 ++ rows15.map Frontier.bytes
theorem min15 : Boot.best 573498 prices15 = {n} := by decide
theorem attained15 : {n} ∈ 573498 :: prices15 := by
  rw [← min15]
  exact Boot.attained _ _
theorem bound15 (x : Nat) (hx : x ∈ prices15) : {n} ≤ x := by
  rw [← min15]
  exact Boot.smallest _ _ _ hx
"""
    return source

def prove(a):
    t=r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],input=certificate(a),
                   text=True,check=True)
    return r.elapsed(t)

def costs(a):
    parts=dict(setup=a['setup']['cpu_s'],control=a['control']['timing']['cpu_s'],
               screen=a['screen']['timing']['cpu_s'],proof=a['proof']['cpu_s'],
               verification=a['verification']['cpu_s'])
    for i,row in enumerate(a['rows']):
        for k in ['timing','decode','build']:
            parts[k+str(i)]=row[k]['cpu_s']
    return dict(parts,warm=round(sum(parts.values()),6),teacher_capture=1721.868249,
                teacher_build=10.287019,prior_replay=BOOT['replay']['cpu_s'] if a['reuse'] else 0)

def check(a):
    c=a['control']
    s=a['screen']['rows']
    x,y=a['rows']
    keys=[[0,2,0]]+[[i,j,k] for i in range(2) for j in (2,6) for k in (1,4,8)]
    if ([r['key'] for r in s]!=keys or y['key']!=min(s[1:],key=lambda r:r['bits'])['key']
        or a['screen']['best']!=y['key'] or x['key']!=keys[0]
        or c['levels']!=receipt(9)['prepare']['levels']
        or c['main']!=selected(receipt(14))['payload'] or x['payload']!=c['main']
        or x['sha256']!=BOOT['image'] or a['cpu']!=costs(a)):
        raise ValueError('cache, selection or costs')
    v=a['verified']
    if (v['members']!=OLD['verified']['members'] or v['output_bytes']!=3141622
        or v['output_sha256']!=BOOT['output'] or v['image_sha256']!=selected(a)['sha256']
        or a['reuse']!=(v['image_sha256']==BOOT['image'])):
        raise ValueError('verification')

def finish(w,corpus):
    import verify_frontier
    a={k:rel.load(w,k) for k in ('setup','control','screen')}
    a['rows']=[rel.load(w,'price'+str(i)) for i in range(2)]
    a['index']=int(a['rows'][1]['total']<a['rows'][0]['total'])
    a['proof']=prove(a)
    t=r.clock()
    row=selected(a)
    image=(w/f"case{a['index']}"/'candidate').read_bytes()
    if r.digest(image)!=row['sha256'] or len(image)!=row['total']:raise ValueError('image')
    a['reuse']=row['sha256']==BOOT['image']
    if a['reuse']:
        target=bytearray()
        for x in OLD['verified']['members']:
            data=(corpus/x['name']).read_bytes()
            if len(target)!=x['offset'] or len(data)!=x['size'] or r.digest(data)!=x['sha256']:
                raise ValueError('member')
            target.extend(data)
        a['verified']=dict(image_sha256=r.digest(image),output_sha256=r.digest(target),
            output_bytes=len(target),members=OLD['verified']['members'],timing=BOOT['replay'])
    else:
        a['verified']=verify_frontier.verify(image,corpus,row)
    r.s.write(w/'winner.run',image)
    a['verification']=r.elapsed(t)
    a['cpu']=costs(a)
    check(a)
    (w/'round15.json').write_text(json.dumps(a,indent=2)+'\n')
    print(a['cpu'])

if __name__=='__main__':
    if sys.argv[1:]==['check']:
        a=receipt(15)
        check(a)
        print(prove(a))
    else:
        w,archive,corpus,old,signals=map(Path,sys.argv[1:])
        w.mkdir()
        setup(w,archive,corpus,old,signals)
        screen(w)
        for i in range(2):price(w,i)
        finish(w,corpus)
