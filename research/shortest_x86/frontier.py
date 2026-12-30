"""Full Calgary finite searches. Each stage replays its selected executable."""
from pathlib import Path
import json
import subprocess
import sys

import discovery as d
from discovery import r, c, HERE

N = 18022496
EXTRA = 4800


def prior():
    return json.loads((HERE / 'discovery.json').read_text())


def prepare(w, archive, corpus, trace):
    t = r.clock()
    target, src, side, meta = r.prepare(w, archive, corpus, trace)
    main = (w / 'neither.bin').read_bytes()
    old = prior()
    if r.digest(main + side) != old['common_sha256']:
        raise ValueError('common streams')
    geo, gc = d.stream(w, (corpus / 'geo').read_bytes(), c.setting(7),
                       d.config(w, old['plans'], 5))
    pic, pc = d.stream(w, (corpus / 'pic').read_bytes(), 'multi', d.neighborhood(1))
    if [gc['sha256'], pc['sha256']] != [old['streams'][i]['sha256'] for i in (5, 7)]:
        raise ValueError('specialist streams')
    (w / 'geo.bin').write_bytes(geo)
    (w / 'pic.bin').write_bytes(pic)
    (w / 'side.bin').write_bytes(side)
    return target, src, dict(timing=r.elapsed(t), input=meta, geo=gc, pic=pc)


def transform(w, nmain, ngeo, modifier, geo_defs=None, spatial=None):
    if geo_defs is None:
        geo_defs = d.config(w, prior()['plans'], 5)
    if spatial is None:
        spatial = d.neighborhood(1)
    header = ''.join('#define '+s+'\n' for s in geo_defs + spatial)
    adapt = c.adapter(7, 1, ngeo, nmain)
    return lambda code: header + modifier(adapt(code))


def build(w, src, main, modifier, *, geo=None, pic=None, geo_defs=None, spatial=None, flags=()):
    if geo is None:
        geo = (w / 'geo.bin').read_bytes()
    if pic is None:
        pic = (w / 'pic.bin').read_bytes()
    side = (w / 'side.bin').read_bytes()
    packet = geo + main + side + pic
    blob, meta = r.rec.build(w, src, 0, packet, transform(
        w, len(main), len(geo), modifier, geo_defs, spatial), flags=flags)
    return blob, dict(main=len(main), geo=len(geo)-EXTRA, pic=len(pic),
                      packet=r.digest(packet), inner=r.digest(blob), build=meta['build'])


def instrument(code):
    code = r.once(code, 'void pru(){', '''
static unsigned short aux[5]={2048,2048,2048,2048,2048};
void pru(){''')
    code = r.once(code, 'if(fails&255)\npr=pt*6+', '''
aux[0]=pr;aux[1]=pu;aux[2]=pv;aux[3]=pz;aux[4]=pt;
if(fails&255)
pr=pt*6+''')
    code = r.once(code, 'class Der{', '''
static unsigned short records[4096][16];
static int used;
static void flushRecords(){
    const B *p=(const B*)records;
    long size=32*used;
    while(size>0){
        long n;
        asm volatile("syscall":"=a"(n):"a"(1L),"D"(2L),"S"(p),"d"(size):"rcx","r11","memory");
        if(n==-4)continue;
        if(n<=0)exit(6);
        size-=n;p+=n;
    }
    used=0;
}
class Der{''')
    code = r.once(code, 'post.learn(y);pru();', '''
auto f=records[used++];
f[0]=2*pr+y;
for(int n=0;n<5;n++)f[1+n]=aux[n];
f[6]=order+256*fnu;f[7]=c0;
for(int n=0;n<8;n++)f[n+8]=m.pr[n];
if(used==4096)flushRecords();
post.learn(y);pru();''')
    return r.once(code, '  for (Z i = 0; i < sizeof output;', '  flushRecords();\n  for (Z i = 0; i < sizeof output;')


def capture(w, archive, corpus, trace):
    t = r.clock()
    target, src, report = prepare(w, archive, corpus, trace)
    blob, report['control'] = build(w, src, (w/'neither.bin').read_bytes(), lambda x: x)
    n = 500712 + 5702 + report['control']['geo'] + report['control']['pic']
    image, _ = r.rec.wrap(w/'0', blob, n, 3, r.normalize, mixed=True, extra=EXTRA)
    if r.digest(image) != prior()['winner']['sha256']:
        raise ValueError('baseline mismatch')
    blob, report['probe'] = build(w, src, (w/'neither.bin').read_bytes(), instrument)
    report['verified'] = {}
    r.replay(blob, report['verified'], target, w/'signals')
    if (w/'signals').stat().st_size != N*32:
        raise ValueError('signal length')
    with (w/'signals').open('rb') as f, trace.open('rb') as a:
        while block := f.read(32*65536):
            if block[::32] != (ref := a.read(len(block)//16))[::2] or block[1::32] != ref[1::2]:
                raise ValueError('trace mismatch')
    import hashlib
    with (w/'signals').open('rb') as f:
        report['signals'] = hashlib.file_digest(f, 'sha256').hexdigest()
    report['total'] = r.elapsed(t)
    return report


def close(w, blob, meta, **kwargs):
    n = meta['main'] + meta['geo'] + meta['pic'] + 5702
    image, price = r.rec.wrap(w/'0', blob, n, 3, r.normalize, mixed=True, extra=EXTRA, **kwargs)
    if len(image) != n + price['compressed'] + price['bootstrap']:
        raise ValueError('missing component')
    return image, dict(**meta, price=price, total=len(image), sha256=r.digest(image))


def grid1():
    yield [0, 0, 0, 0]
    for warp in (1, 2):
        for slope in (14, 15, 16, 17):
            yield [warp, slope, 0, 0]
    for warp in (0, 2):
        for steps in (2, 3, 5, 6):
            for shift in (18, 20, 22, 24):
                yield [warp, 15, steps, shift]


def specialized(spec):
    if not spec[0] and not spec[2]:
        return lambda code: code
    header = ''.join(f'#define {k} {v}\n' for k,v in zip(('WARP','SLOPE','STEPS','SHIFT'),spec))
    return lambda code: header+'#include "residue.h"\n'+r.once(code,'Post<0> post{};', 'Refit post{};')


def trial1(w, src, labels, key):
    t = r.clock()
    if not key[0] and not key[2]:
        main = (w/'neither.bin').read_bytes()
    else:
        tool = r.s.backend().tool
        defs = [f'-D{k}={v}' for k,v in zip(('WARP','SLOPE','STEPS','SHIFT'),key)]
        tool(w, 'g++', '-O3', *defs, HERE/'reprice.cpp', '-o', 'recoder')
        tool(w,'./recoder',data=labels)
        main = (w/'trial.bin').read_bytes()
    cost = r.elapsed(t)
    blob, meta = build(w,src,main,specialized(key))
    image, row = close(w,blob,meta)
    row.update(key=key, recode=cost)
    return image,row


def search1(w, archive, corpus, trace):
    start=r.clock()
    target,src,prep=prepare(w,archive,corpus,trace)
    labels=(w/'side.bin').read_bytes()[:4]+trace.read_bytes()[:N*2]
    rows=[]
    best=None
    for i,key in enumerate(grid1()):
        image,row=trial1(w,src,labels,key)
        if not i and row['sha256']!=prior()['winner']['sha256']:
            raise ValueError('changed discovery control')
        rows.append(row)
        print(i,key,row['main'],row['total'],file=sys.stderr,flush=True)
        if best is None or len(image)<len(best):
            best=image
    return dict(stage=1,rows=rows,prepare=prep,search=r.elapsed(start)),best,target


def keys(stage):
    return list(globals()[f'grid{stage}']())


def receipt(i):
    return json.loads((HERE/f'round{i}.json').read_text()) if i else prior()


def selected(data):
    return data['rows'][data['index']]


def validate_price(data, previous, i):
    if data['prepare']['input']['trace']!=r.TRACE:
        raise ValueError('incorrect historical trace')
    if (i==2 or 5<=i<=9) and data['signals']!=SIGNALS:
        raise ValueError('incorrect signals')
    grid=keys(i)
    rows=data['rows']
    if not grid or len(grid)!=len(rows) or i!=data['stage']:
        raise ValueError('incomplete grid')
    if (rows[0]['sha256']!=previous['winner']['sha256'] or
            rows[0]['total']!=previous['winner']['total']):
        raise ValueError('changed control')
    if len(set(map(tuple,grid)))!=len(grid):
        raise ValueError('repeated key')
    control=rows[0]
    fixed={
        1:('geo','pic'),2:('geo','pic'),3:('main','geo'),4:('main','geo'),
        5:('geo','pic'),6:('main','pic'),7:('geo','pic'),
        8:('main','geo','pic','packet','inner'),9:('geo','pic'),
        10:('main','geo','pic','packet'),
    }[i]
    lean=[]
    for k,(a,key) in enumerate(zip(rows,grid)):
        for field in ('sha256','packet','inner'):
            value=a[field]
            if not isinstance(value,str) or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):
                raise ValueError('bad digest')
        if any(a[field]!=control[field] for field in fixed):
            raise ValueError('changed fixed component')
        if i==10 and (a['packet']!=selected(previous)['packet'] or a['flags']!=LAYOUTS[k].split()):
            raise ValueError('layout mismatch')
        if a['key']!=key:
            raise ValueError('wrong candidate order')
        parts=[k,a['main'],a['geo'],a['pic'],a['price']['compressed'],a['price']['bootstrap'],a['total']]
        if any(type(x) is not int or not 0<=x<2**32 for x in parts):
            raise ValueError('invalid cost')
        if sum(parts[1:-1])+5702!=parts[-1]:
            raise ValueError('size mismatch')
        lean.append('⟨'+','.join(map(str,parts))+'⟩')
    index=min(range(len(rows)),key=lambda j:rows[j]['total'])
    if data['index']!=index:
        raise ValueError('wrong selection')
    return lean


def validate_replay(data):
    w=data['winner']
    a=selected(data)
    if (w['total'],w['sha256'])!=(a['total'],a['sha256']):
        raise ValueError('image mismatch')
    if w['output_sha256']!=prior()['winner']['output_sha256'] or w['output_bytes']!=3141622:
        raise ValueError('incorrect reconstruction')
    if any(not 0<=data['cpu'][k]<float('inf') for k in ('search','proof','replay','total')):
        raise ValueError('invalid CPU time')
    if data['cpu']!=costs(data):
        raise ValueError('timing mismatch')


def certificate(data):
    old=prior()
    d.validate(old)
    text=d.certificate(old)+'\n'+(HERE/'Frontier.lean').read_text().removeprefix('import Std')
    text+='\n'+(HERE/'Grid.lean').read_text().removeprefix('import Std')
    text+='\n'+(HERE/'Comparison.lean').read_text().removeprefix('import Std')
    text+='\ntheorem min0 : Frontier.Minimum discoveredCost 578015 := discoveryMinimum\n'
    for i in range(1,data['stage']+1):
        cur=data if i==data['stage'] else receipt(i)
        if cur is not data:
            validate_replay(cur)
        entries=validate_price(cur,old,i)
        extra=HERE/f'Round{i}.lean'
        if i>=2:
            text+='\n'+extra.read_text().removeprefix('import Std')+'\n'
        n=selected(cur)['total']
        p='discoveredCost' if i==1 else f'cost{i-1}'
        text+=f'\ndef rows{i} : List Frontier.Row := [\n'+',\n'.join(entries)+']\n'
        text+=f"""
theorem grid{i} : Grid.round{i} = {[a['key'] for a in cur['rows']]} := by decide
theorem check{i} : Frontier.check rows{i} Grid.round{i}.length {cur['index']} {n} {old['winner']['total']} = true := by
  rw [grid{i}]
  decide
def cost{i} := Frontier.union {p} (Frontier.admissible Grid.round{i}.length rows{i})
theorem min{i} : Frontier.Minimum cost{i} {n} := Frontier.expand min{i-1} check{i}
"""
        if n<old['winner']['total']:
            text+=f"""
theorem outside{i} : ¬ ∃ a, {p} a {n} :=
  Comparison.outside {p} _ {n} min{i-1}.2.2 (by decide)
"""
        old=cur
    if data['stage']==10:
        reader=selected(data)['price']
        total=reader['compressed']+reader['bootstrap']
        text+=f"""
theorem fixed10 : rows10.all (fun row => decide
    (row.main+5702+row.geo+row.pic = Comparison.fixedBytes ∧
     {total} ≤ row.reader+row.bootstrap)) = true := by decide

theorem layoutFloor10 (row : Frontier.Row) (h : row ∈ rows10) :
    row.main+5702+row.geo+row.pic = Comparison.fixedBytes ∧
    {total} ≤ row.reader+row.bootstrap := by
  have hall := fixed10
  simp only [List.all_eq_true,decide_eq_true_eq] at hall
  exact hall row h
"""
        if n>568882:
            text+=f"""
theorem remaining10 : ∀ a c, cost10 a c → 568882 + {n-568882} ≤ c :=
  min10.2.2
"""
    return text


def prove(data):
    t=r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],
                   input=certificate(data),text=True,check=True)
    return r.elapsed(t)


def costs(data):
    return dict(search=data['search']['cpu_s'], proof=data['proof']['cpu_s'],
                replay=data['winner']['replay']['cpu_s'],
                total=round(data['search']['cpu_s']+data['proof']['cpu_s']+
                            data['winner']['replay']['cpu_s'],6))


def finish(data, image, target):
    if r.digest(image)!=selected(data)['sha256'] or len(image)!=selected(data)['total']:
        raise ValueError('image mismatch')
    data['proof']=prove(data)
    print('Lean passed',data['stage'],data['proof'],file=sys.stderr,flush=True)
    data['winner']=dict(total=len(image),sha256=r.digest(image))
    r.replay(image,data['winner'],target)
    data['cpu']=costs(data)
    validate_replay(data)
    return data


def grid2():
    yield [0,0,0]
    for inputs in (6,14):
        for layers in (2,3,4,6):
            for rate in (10,12,14,16,18):
                yield [inputs,layers,rate]


EXPERT_MACROS=('INPUTS','LAYERS','RATE','BANKS','PPM_DEPTH','PPM_ESCAPE','PPM_UPDATE','CONDITION','SHARED')


def signal_reader(key):
    header=''.join(f'#define {k} {v}\n' for k,v in zip(EXPERT_MACROS,key))
    def modify(code):
        code=r.once(code,'void pru(){','static unsigned short aux[5]={2048,2048,2048,2048,2048};\nvoid pru(){')
        code=r.once(code,'if(fails&255)\npr=pt*6+', '''
aux[0]=pr;aux[1]=pu;aux[2]=pv;aux[3]=pz;aux[4]=pt;
if(fails&255)
pr=pt*6+''')
        code=r.once(code,'class Der{',header+'''
#include "expert.h"
struct ExpertView: Expert {
    unsigned forecast(int p){
        H f[16];
        f[0]=2*p;
        for(int n=0;n<5;n++)f[1+n]=aux[n];
        f[6]=order+256*fnu;f[7]=c0;
        for(int n=0;n<8;n++)f[n+8]=m.pr[n];
        return Expert::forecast(f);
    }
};
class Der{''')
        return r.once(code,'Post<0> post{};', 'ExpertView post{};')
    return modify


def signals_path(w):
    return w.parent/'base'/'signals'


def verify_signals(w):
    import hashlib
    with signals_path(w).open('rb') as f:
        sha=hashlib.file_digest(f, 'sha256').hexdigest()
    if sha!=SIGNALS:
        raise ValueError('teacher signals changed')
    return sha


def encode_expert(w,key,cache=None):
    t=r.clock()
    defs=[f'-D{k}={v}' for k,v in zip(EXPERT_MACROS,key)]
    if cache:
        defs.append('-D'+cache)
    r.s.backend().tool(w,'g++','-O3','-ffp-contract=off',*defs,HERE/'experts.cpp','-o','recoder')
    with signals_path(w).open('rb') as f:
        subprocess.run(['./recoder'],cwd=w,stdin=f,check=True)
    main=(w/'trial.bin').read_bytes()
    return main,r.elapsed(t)


def trial2(w,src,key):
    main,cost=encode_expert(w,key)
    blob,meta=build(w,src,main,signal_reader(key))
    image,row=close(w,blob,meta)
    row.update(key=key,recode=cost)
    return image,row


def search2(w,archive,corpus,trace):
    t=r.clock()
    signals=verify_signals(w)
    target,src,prep=prepare(w,archive,corpus,trace)
    old=receipt(1)
    labels=(w/'side.bin').read_bytes()[:4]+trace.read_bytes()[:N*2]
    best,base=trial1(w,src,labels,selected(old)['key'])
    if base['sha256']!=old['winner']['sha256']:
        raise ValueError('control mismatch')
    base['key']=[0,0,0]
    rows=[base]
    for key in list(grid2())[1:]:
        image,row=trial2(w,src,key)
        print(len(rows),key,row['main'],row['total'],file=sys.stderr,flush=True)
        rows.append(row)
        if len(image)<len(best):
            best=image
    return dict(stage=2,rows=rows,prepare=prep,signals=signals,search=r.elapsed(t)),best,target
SIGNALS='c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'


def main_route(w,src,trace):
    old=receipt(2)
    key=selected(old)['key']
    if key[0]:
        verify_signals(w)
        image,row=trial2(w,src,key)
        modify=signal_reader(key)
    else:
        key=selected(receipt(1))['key']
        labels=(w/'side.bin').read_bytes()[:4]+trace.read_bytes()[:N*2]
        image,row=trial1(w,src,labels,key)
        modify=specialized(key)
    if row['sha256']!=old['winner']['sha256']:
        raise ValueError('teacher control mismatch')
    main=(w/'trial.bin').read_bytes() if any(key) else (w/'neither.bin').read_bytes()
    (w/'selected.bin').write_bytes(main)
    return main,modify,image,row


def grid3():
    for direction in range(4):
        for mode in range(3):
            for rate in (13,12,14):
                yield [direction,mode,rate]


def view(key):
    if key==[0,0,13]:
        return d.neighborhood(1)
    return d.neighborhood(1)+[f'RASTER_DIRECTION {key[0]}',f'RASTER_MODE {key[1]}',f'RASTER_RATE {key[2]}']


def search3(w,archive,corpus,trace):
    t=r.clock()
    target,src,prep=prepare(w,archive,corpus,trace)
    main,mod,best,control=main_route(w,src,trace)
    raw=(corpus/'pic').read_bytes()
    rows=[]
    for i,key in enumerate(grid3()):
        if i:
            defs=view(key)
            pic,info=d.stream(w,raw,'multi',defs)
            blob,meta=build(w,src,main,mod,pic=pic,spatial=defs)
            image,row=close(w,blob,meta)
            row['stream']=info
        else:
            row,image=control,best
        row['key']=key
        rows.append(row)
        if len(image)<len(best):
            best=image
        print(i,key,row['pic'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=3,rows=rows,prepare=prep,search=r.elapsed(t)),best,target


def grid4():
    yield [0,0,0]
    for height in (8,12,16):
        for chain in (256,2048):
            for unit in (3,6):
                yield [height,chain,unit]


def patch_view(key):
    defs=view(selected(receipt(3))['key'])
    if not key[0]:
        return defs
    return defs+[f'{k} {v}' for k,v in zip(('PATCH_ROWS','PATCH_CHAIN','PATCH_UNIT'),key)]


def patch_adapter(mod,key):
    if not key[0]:
        return mod
    return lambda code:'#include "patch.h"\n'+mod(code)


def search4(w,archive,corpus,trace):
    t=r.clock()
    target,src,prep=prepare(w,archive,corpus,trace)
    main,mod,_,_=main_route(w,src,trace)
    raw=(corpus/'pic').read_bytes()
    best=None
    rows=[]
    for i,key in enumerate(grid4()):
        defs=patch_view(key)
        pic,info=d.stream(w,raw,'multi',defs)
        blob,meta=build(w,src,main,patch_adapter(mod,key),pic=pic,spatial=defs)
        image,row=close(w,blob,meta)
        if not i and row['sha256']!=receipt(3)['winner']['sha256']:
            raise ValueError('raster control mismatch')
        row.update(key=key,stream=info)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['pic'],row['total'],info['timing']['cpu_s'],file=sys.stderr,flush=True)
    return dict(stage=4,rows=rows,prepare=prep,search=r.elapsed(t)),best,target


def grid5():
    yield [14,6,12,0]
    for banks in (1,2,3,4,7):
        for inputs in (14,16):
            for rate in (11,12,13,14):
                yield [inputs,6+4*banks.bit_count(),rate,banks]


def fixed_picture(w,corpus):
    patch=selected(receipt(4))['key']
    defs=patch_view(patch)
    pic,meta=d.stream(w,(corpus/'pic').read_bytes(),'multi',defs)
    return patch,defs,pic,meta


def search5(w,archive,corpus,trace):
    t=r.clock()
    signals=verify_signals(w)
    target,src,prep=prepare(w,archive,corpus,trace)
    patch,defs,pic,prep['selected_pic']=fixed_picture(w,corpus)
    best=None
    rows=[]
    for i,key in enumerate(grid5()):
        main,cost=encode_expert(w,key)
        mod=patch_adapter(signal_reader(key),patch)
        blob,meta=build(w,src,main,mod,pic=pic,spatial=defs)
        image,row=close(w,blob,meta)
        if not i and row['sha256']!=receipt(4)['winner']['sha256']:
            raise ValueError('expert control mismatch')
        row.update(key=key,recode=cost)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['main'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=5,rows=rows,prepare=prep,signals=signals,search=r.elapsed(t)),best,target


def grid6():
    yield [0,0,0,0]
    for prior_bits in (8,16,22,28):
        for scale in (22,26,30):
            for memory,cap in ((4,5),(8,5),(16,5),(8,10),(16,10)):
                yield [prior_bits,scale,memory,cap]


def numeric(w,key):
    defs=d.config(w,prior()['plans'],5)
    if key[0]:
        macros=('GEO_PRIOR','GEO_TENTHS','GEO_MEMORY','GEO_CAP')
        defs.extend(f'{k} {v}' for k,v in zip(macros,key))
    return defs


def fixed_expert(w,corpus,prep,key):
    patch,defs,pic,prep['selected_pic']=fixed_picture(w,corpus)
    main,prep['selected_main']=encode_expert(w,key)
    return main,patch_adapter(signal_reader(key),patch),dict(pic=pic,spatial=defs)


def search6(w,archive,corpus,trace):
    t=r.clock()
    signals=verify_signals(w)
    target,src,prep=prepare(w,archive,corpus,trace)
    main,mod,options=fixed_expert(w,corpus,prep,selected(receipt(5))['key'])
    raw=(corpus/'geo').read_bytes()
    best=None
    rows=[]
    for i,key in enumerate(grid6()):
        defs=numeric(w,key)
        geo,info=d.stream(w,raw,c.setting(7),defs)
        blob,meta=build(w,src,main,mod,geo=geo,geo_defs=defs,**options)
        image,row=close(w,blob,meta)
        if not i and row['sha256']!=receipt(5)['winner']['sha256']:
            raise ValueError('numeric control mismatch')
        row.update(key=key,stream=info)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['geo'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=6,rows=rows,prepare=prep,signals=signals,search=r.elapsed(t)),best,target


def grid7():
    yield [0,0,0,0]
    for depth in (4,8,12):
        for escape in (1,2):
            for update in (0,1):
                for delta in (0,1):
                    yield [depth,escape,update,delta]


def ppm_recipe(key):
    inputs,layers,rate,banks=selected(receipt(5))['key']
    depth,escape,update,delta=key
    return [inputs,layers,rate+delta,banks,depth,escape,update]


def fixed_numeric(w,corpus,prep):
    defs=numeric(w,selected(receipt(6))['key'])
    stream,prep['selected_geo']=d.stream(w,(corpus/'geo').read_bytes(),c.setting(7),defs)
    return dict(geo=stream,geo_defs=defs)


def search7(w,archive,corpus,trace):
    t=r.clock()
    signals=verify_signals(w)
    target,src,prep=prepare(w,archive,corpus,trace)
    options=fixed_numeric(w,corpus,prep)
    patch,defs,pic,prep['selected_pic']=fixed_picture(w,corpus)
    best=None
    rows=[]
    for i,key in enumerate(grid7()):
        recipe=ppm_recipe(key)
        main,cost=encode_expert(w,recipe)
        mod=patch_adapter(signal_reader(recipe),patch)
        blob,meta=build(w,src,main,mod,pic=pic,spatial=defs,**options)
        image,row=close(w,blob,meta)
        if not i and row['sha256']!=receipt(6)['winner']['sha256']:
            raise ValueError('PPM control mismatch')
        row.update(key=key,recode=cost)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['main'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=7,rows=rows,prepare=prep,signals=signals,search=r.elapsed(t)),best,target


def grid8():
    yield [32,14,50,877]
    for width in (20,24,28,32):
        for prior_milli in (9,14,20):
            for alpha_milli in (25,50):
                for rate in (500,750,1000,1300):
                    yield [width,prior_milli,alpha_milli,rate]


def configure_prefix(w,key):
    if key==[32,14,50,877]:
        return {}
    width,prior_milli,alpha_milli,rate=key
    masks=','.join(hex(x)+'ul' for x in d.seed_masks()[:width])
    (w/'0'/'masks.inc').write_text(f"""static const Z masks[]={{ {masks} }};
#define PREFIX_WIDTH {width}
#define PREFIX_PRIOR {prior_milli}e-3f
#define PREFIX_ALPHA {alpha_milli}e-3f
#define PREFIX_RATE {rate}e-13f
""")
    return dict(custom_masks=True)


def search8(w,archive,corpus,trace):
    t=r.clock()
    signals=verify_signals(w)
    target,src,prep=prepare(w,archive,corpus,trace)
    recipe=ppm_recipe(selected(receipt(7))['key'])
    main,mod,options=fixed_expert(w,corpus,prep,recipe)
    blob,meta=build(w,src,main,mod,**fixed_numeric(w,corpus,prep),**options)
    best=None
    rows=[]
    for i,key in enumerate(grid8()):
        image,row=close(w,blob,meta,**configure_prefix(w,key))
        if not i and row['sha256']!=receipt(7)['winner']['sha256']:
            raise ValueError('prefix control mismatch')
        row.update(key=key)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['price']['compressed'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=8,rows=rows,prepare=prep,signals=signals,search=r.elapsed(t)),best,target


def grid9():
    yield [0,0,0]
    for curvature in (1,4,16):
        for shared in (0,1,3,6):
            if curvature==1 and not shared:
                continue
            for rate in (11,12,13):
                yield [curvature,shared,rate]


def gradient_recipe(key):
    base=ppm_recipe(selected(receipt(7))['key'])
    if key[0]:
        base[2]=key[2]
        base.extend(key[:2])
    return base


def search9(w,archive,corpus,trace):
    t=r.clock()
    signals=verify_signals(w)
    target,src,prep=prepare(w,archive,corpus,trace)
    options=fixed_numeric(w,corpus,prep)
    patch,defs,pic,prep['selected_pic']=fixed_picture(w,corpus)
    best=None
    rows=[]
    for i,key in enumerate(grid9()):
        recipe=gradient_recipe(key)
        # Only the host reuses predictions. The reader still computes all
        # probabilities from scratch. Row zero includes the recording CPU.
        main,cost=encode_expert(w,recipe,'CACHED_PPM' if i else 'LOG_PPM')
        if not i and recipe[4]:
            prep['levels']=r.digest((w/'levels').read_bytes())
        mod=patch_adapter(signal_reader(recipe),patch)
        blob,meta=build(w,src,main,mod,pic=pic,spatial=defs,**options)
        image,row=close(w,blob,meta,**configure_prefix(w,selected(receipt(8))['key']))
        if not i and row['sha256']!=receipt(8)['winner']['sha256']:
            raise ValueError('gradient control mismatch')
        row.update(key=key,recode=cost)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['main'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=9,rows=rows,prepare=prep,signals=signals,search=r.elapsed(t)),best,target


# As in the earlier fixed-stream optimizer, keep exactly the same packet.
# Price each reader after normalization and actual prefix compression.
LAYOUTS=(
    '', '-fno-inline-small-functions', '-fno-tree-ter', '-fno-tree-pre',
    '-fno-guess-branch-probability', '-fno-reorder-blocks', '-fno-tree-fre',
    '-fno-tree-dominator-opts', '-fno-schedule-insns2', '-fno-tree-loop-optimize',
    '-fno-tree-scev-cprop', '-fno-tree-loop-im', '-fno-tree-switch-conversion',
    '-fno-crossjumping', '-fno-reorder-functions', '-fno-toplevel-reorder',
    '-fno-ipa-cp', '-fno-ipa-sra', '-fno-caller-saves', '-fno-jump-tables',
    '-finline-functions-called-once', '-Os', '-fno-inline-functions',
    '-fno-inline-small-functions -fno-tree-ter', '-fno-omit-frame-pointer',
)


def grid10():
    for i in range(len(LAYOUTS)):
        yield [i]


def split_incumbent(image,row,headers):
    if len(image)!=row['total'] or r.digest(image)!=row['sha256']:
        raise ValueError('wrong incumbent')
    ng,nm,np=row['geo'],row['main'],row['pic']
    tail=image[-(ng+nm+5702+np):]
    if len(headers)!=EXTRA or r.digest(headers+tail)!=row['packet']:
        raise ValueError('packet changed')
    return headers+tail[:ng],tail[ng:ng+nm],tail[-np:]


def search10(w,archive,corpus,trace,incumbent):
    t=r.clock()
    target,src,prep=prepare(w,archive,corpus,trace)
    old=selected(receipt(9))
    geo,main,pic=split_incumbent(incumbent.read_bytes(),old,(w/'geo.bin').read_bytes()[:EXTRA])
    geo_defs=numeric(w,selected(receipt(6))['key'])
    patch=selected(receipt(4))['key']
    mod=patch_adapter(signal_reader(gradient_recipe(old['key'])),patch)
    prefix=selected(receipt(8))['key']
    best=None
    rows=[]
    for i,key in enumerate(grid10()):
        flags=LAYOUTS[i].split()
        blob,meta=build(w,src,main,mod,pic=pic,spatial=patch_view(patch),
                        geo=geo,geo_defs=geo_defs,flags=flags)
        image,row=close(w,blob,meta,**configure_prefix(w,prefix))
        if not i and row['sha256']!=old['sha256']:
            raise ValueError('layout control mismatch')
        if row['packet']!=old['packet']:
            raise ValueError('packet changed')
        row.update(key=key,flags=flags)
        rows.append(row)
        if best is None or len(image)<len(best):
            best=image
        print(i,key,row['price']['compressed'],row['total'],file=sys.stderr,flush=True)
    return dict(stage=10,rows=rows,prepare=prep,search=r.elapsed(t)),best,target
