"""Profile and exploit the redundant resource map in pinned Calgary obj2."""
import json,struct,subprocess,sys
from pathlib import Path
from typeset import st,r,HERE,reader,require

def inject(src,variant):
    widths=json.loads((HERE/'typeset.json').read_text())['setup']['widths']
    src=reader(src,widths,13)
    field=(HERE/'fork_fields.h').read_text()
    if variant:
        field=r.once(field,'offset+=4+(p[1]*256+p[2])*256+p[3];',
                     'unsigned len;__builtin_memcpy(&len,p,4);offset+=4+__builtin_bswap32(len);')
    if variant>=2:
        field=(HERE/('fork_jump.h' if variant==2 else 'fork_short.h')).read_text()+field
    src=r.once(src,'class Der{',field+'\nclass Der{')
    src=r.once(src,'int dec(){\nU8 c=0;','int dec(){\nint predicted=field(output+1991901,dst-2237540u);\nU8 c=0;')
    if variant>=2:
        src=r.once(src,'U8 c=0;\nfor(int i=0;i<8;i++){\nU3 b=post.forecast',
            'if(predicted<0)predicted=entry(output+1991901,dst-1991901u);\nU8 c=0;\nfor(int i=0;i<8;i++){\nU3 b=post.forecast')
    return r.once(src,'if(x<=mid)++y,z=mid;', '''if(predicted>=0)y=(predicted>>(7-i))&1;
else if(x<=mid)++y,z=mid;''')

def build(w,old,cal,variant,fast=False):
    start=r.clock()
    main=(w/'mapstream').read_bytes()
    side=(w/'wrap').read_bytes()
    label=('check' if fast else 'build')+str(variant)
    inner=st.decoder(w/label,old,main,side,fast,lambda s:inject(s,variant))
    if fast:
        data=subprocess.check_output(['./image'],cwd=w/label)
        require(data==dict(r.cases(cal))['calgary-solid'])
        row=dict(sha=r.digest(data),size=len(data),cached=True)
    else:
        row=st.package(w/('packed'+str(variant)),inner,main,side)
    row.update(variant=variant,stage=r.elapsed(start))
    (w/(label+'.json')).write_text(json.dumps(row))
    print(row,flush=True)

def profile(obj,forecast):
    """Resource lengths include their four-byte prefixes. Costs are ideal log loss."""
    import numpy as np
    require(r.digest(obj)=='8b3e7f028bfefaebdd48a791060a1ab11d1ffd9bf27e0d63b15e58dda0deb984')
    require(r.digest(forecast)=='27c5abe94d560253e68dff5ee5fb05c9417c68e643a57085fc272de797ff4da1')
    samples=np.frombuffer(forecast,dtype='u1').reshape(-1,4)[-8*len(obj):]
    require(np.all(samples[:,2]==11) and np.packbits(samples[:,3]).tobytes()==obj)
    p=(samples[:,0]+256.0*samples[:,1]+.5)/32768
    loss=-np.log2(np.where(samples[:,3],p,1-p)).reshape(-1,8)/8
    byte=loss.sum(1)
    def u(pos,width=2):
        return int.from_bytes(obj[pos:pos+width],'big')
    data,m,size,mlen=struct.unpack('>4I',obj[:16])
    require(data+size==m and m+mlen==len(obj) and obj[m:m+16]==obj[:16])
    t=m+u(m+24)
    refs=[]
    for j in range(u(t)+1):
        h=t+2+j*8
        kind=obj[h:h+4].decode('ascii')
        for k in range(u(h+4)+1):
            q=t+u(h+6)+k*12
            a=data+u(q+5,3)
            z=a+4+u(a,4)
            i=len(refs)
            require(q+5==245639+12*i and z<=m)
            refs.append(dict(kind=kind,id=int.from_bytes(obj[q:q+2],'big',signed=True),
                             start=a,end=z,cost=round(float(byte[a:z].sum()),4)))
    order=sorted(refs,key=lambda x:x['start'])
    pos=data
    for item in order:
        require(item['start']==pos)
        pos=item['end']
    require(pos==m and len(refs)==96)
    for i,item in enumerate(refs):
        rank=2*i-27 if 27<=i<47 else 2*i-66 if 47<=i<67 else i
        require(order[rank]==item)
    code=[s for s in order if s['kind']=='CODE']
    require([v['id'] for v in code]==list(range(15)))
    starts=[]
    for item in code[2:]:
        a=item['start']
        for k in range(u(a+6)):
            base=code[0]['start']+20+u(a+4)+8*k
            require(base+8<=code[0]['end'] and u(base+4)==item['id'])
            addr=a+8+u(base)
            require(addr%2==0 and addr+2<=item['end'] and u(addr)==0x4e56)
            starts.append(addr)
    require(len(set(starts))==len(starts)==360)
    # Aligned word patterns, not a disassembly. Avoid double counting them as savings.
    words={}
    for op in (0x4ead,0x486e,0x487a,0x6000,0x6700,0x6d00):
        offsets=np.array([k+2 for k in range(code[1]['start']+8,m-3,2) if u(k)==op])
        words[hex(op)]=dict(count=len(offsets),following=round(float((byte[offsets]+byte[offsets+1]).sum()),2))
        if op==0x4ead:
            require(all(u(k)%8==2 for k in offsets))
            words[hex(op)]['low_three_bits']=round(float(loss[offsets+1,5:].sum()),2)
    return dict(resources=refs,entry_count=len(starts),words=words,code_cost=round(sum(x['cost'] for x in code),2),
                map_cost=round(float(byte[m:].sum()),2),object_cost=round(float(byte.sum()),2))

def gather(root):
    load=lambda p:json.loads(p.read_text())
    dirs=[root,root,root/'jump',root/'jump']
    return dict(profile=load(root/'profile.json'),
        linked=[load(d/f'build{i}.json') for i,d in enumerate(dirs)],
        replay=[load(dirs[i]/f'check{i}.json') for i in (1,3)],
        streams=[r.digest((dirs[i]/'mapstream').read_bytes()) for i in (0,2)])

def audit(d):
    entries=d['profile']['resources']
    require(len(entries)==96 and d['profile']['entry_count']==360)
    cursor=256
    for i in range(96):
        j=(i if i<27 or i>=67 else (i+27)//2 if i%2 else (i+66)//2)
        require(entries[j]['start']==cursor and entries[j]['end']>=cursor+4)
        cursor=entries[j]['end']
    require(cursor==245484)
    require(d['streams']==['f896ed159192b9f2f9cc39e8d53969161398f48e798aa42db1c3ab27d4a09755',
                           'c68b49f2925003ae26065b35bd5fa6e25203436d7c049569232a6db7acbb5575'])
    require(len(d['linked'])==4 and len(d['replay'])==2)
    for i,b in enumerate(d['linked']):
        require(b['variant']==i and b['main']==(496854 if i<2 else 496757))
        require((b['loader'],b['side'],b['geo'],b['pic'])==(1102,4628,37781,18275))
        require(b['total']==sum(b[k] for k in ('loader','packed','main','side','geo','pic')))
    for i,row in zip([1,3],d['replay']):
        require(row['variant']==i and row['size']==3141622 and row['cached'] and
                row['sha']==json.loads((HERE/'adaptive_reference.json').read_text())['output'])
    best=min(d['linked'],key=lambda row:row['total'])
    require(best['variant']==3 and best['total']==571670)
    return best['total']

def run(w,prior,old,cal):
    start=r.clock()
    w.mkdir()
    (w/'jump').mkdir()
    result=profile((cal/'obj2').read_bytes(),(prior/'forecast').read_bytes())
    (w/'profile.json').write_text(json.dumps(result))
    require(r.digest((prior/'wrap').read_bytes())=='30e42796f4ab571f95d19c4198c58e3a16b8a22d56eb11931a94ebaceea970ae')
    for group,d in enumerate([w,w/'jump']):
        for name in ['forecast','wrap']:
            (d/name).symlink_to(prior/name)
        flags=['-DJUMPS'] if group else []
        subprocess.run(['g++','-O3','-I',(prior/'forecast').resolve().parent,*flags,HERE/'fork_stream.cpp','-o','encode'],cwd=d,check=True)
        with (d/'forecast').open('rb') as f:
            subprocess.run(['./encode'],cwd=d,stdin=f,check=True)
        for variant in [group*2,group*2+1]:
            build(d,old,cal,variant)
        build(d,old,cal,group*2+1,True)
    report=gather(w)
    print(audit(report))
    report['run']=r.elapsed(start)
    (w/'fork.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    if len(sys.argv)==1:
        print(audit(json.loads((HERE/'fork.json').read_text())))
    else:
        run(*(Path(arg).resolve() for arg in sys.argv[1:]))
