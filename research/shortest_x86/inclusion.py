"""Lossless import for the Linux compiler profile. Does not run foreign code."""
import json, re, subprocess, sys, zipfile
from pathlib import Path
from regions import HERE, cases, digest, clock, elapsed

ZIP='61ba916a54585498b08d2a7b650fa11377e26f3e886298403ffc59bc2b450610'
CPP='2bb734dde4ceae1eef4c047c9a817f7c0a555c7b036b6ca26b4b3a7461facb60'
MODEL='8713fe6a37da62528794acea61e38f76a13fb03ff6bee91a0c6273176240c92d'
PACKED='10c918ad87ee6069ad3b291a2a60cb30227f2eafd4484211e969756b6ef618d1'
DATA='32b9a9bce83cae01285e3793ca2d1145eb915ef04eb3941ab171f6c8c23dd476'
DATE=b'48036 20261221095230'
LIB={'libzpaq.cpp':'151eb6bd83cb6c6f5261d64b1db49358710f844ee1a2aa4b9cb63e17319df122',
     'libzpaq.h':'08bd9ce17ce018468e35721e2c6a8bd13c0c5e397ce4e9c90c52aec389662f79'}

def check(ok,what):
    if not ok:
        raise ValueError(what)

def routed(i):
    return i%12432%5576<200 and i>>8!=384

def lag(j):
    return 200 if j<4728 else 328

def split(geo):
    moved=bytes(v for i,v in enumerate(geo) if routed(i))
    rest=bytes(v for i,v in enumerate(geo) if not routed(i))
    delta=bytes((v-(moved[j-lag(j)] if j>=200 else 0))%256 for j,v in enumerate(moved))
    return delta,rest

def restore(delta,rest):
    moved=bytearray(delta)
    for j in range(200,len(moved)):
        moved[j]=(moved[j]+moved[j-lag(j)])%256
    lanes=[iter(rest),iter(moved)]
    out=bytearray()
    for i in range(len(delta)+len(rest)):
        v=next(lanes[routed(i)],None)
        check(v is not None,'lane length')
        out.append(v)
    return bytes(out)

def payload(cal,raw,ref):
    # Rebuild the descriptors and length fields, retaining five coded intervals.
    groups=ref['files']
    check(len(set(sum(groups,[])))==14 and len(sum(groups,[]))==14,'members')
    hdr=bytearray()
    sizes=[]
    for i,group in enumerate(groups):
        count=0
        for j,name in enumerate(group):
            n=(cal/name).stat().st_size
            count+=n
            hdr.extend((n*2+int(i>0 and j==0)).to_bytes(3,'little')+name.encode()+b'\0')
        sizes.append(count)
    for size in ref['sizes'][:-1]:
        hdr.extend(size.to_bytes(3,'little'))
    streams=[]
    pos=len(hdr)
    for size in ref['sizes']:
        streams.append(raw[pos:pos+size])
        pos+=size
    rebuilt=bytes(hdr)+b''.join(streams)
    check(pos==len(raw) and rebuilt==raw and digest(rebuilt)==DATA,'payload')
    geo=(cal/'geo').read_bytes()
    delta,rest=split(geo)
    check(restore(delta,rest)==geo and len(delta)==4928,'seismic')
    sizes[1]+=len(delta)
    sizes[3]-=len(delta)
    return rebuilt,dict(header=len(hdr),streams=list(map(len,streams)),decoded=sizes,
                        hashes=list(map(digest,streams)),moved=len(delta),delta=digest(delta))

def lift(src):
    # Lossless source modules. Private C++ method bodies remain foreign kernels.
    check(digest(src)==CPP,'unexpected decoder')
    begin=src.index(b'const IG IN[5]=')
    end=src.index(b';',begin)
    profiles=[list(map(int,v.split(b','))) for v in
              re.findall(rb'\{([0-9,]+)\}',src[begin:end])]
    check(len(profiles)==5 and all(len(v)==5 for v in profiles),'profiles')
    parts=re.split(rb'(?=struct [A-Z]{2}\{)',src[:begin])
    names=['prelude']+[p[7:9].decode() for p in parts[1:]]
    nodes=[]
    for name,p in zip(names,parts):
        nodes.append(dict(symbol=name,bytes=len(p),hash=digest(p)))
    table=b'const IG IN[5]={'+b','.join(
        ('{'+','.join(map(str,row))+'}').encode() for row in profiles)+b'}'
    rebuilt=b''.join(parts)+table+src[end:]
    check(rebuilt==src,'source lowering')
    return rebuilt,dict(fragments=nodes,profiles=profiles,
                        driver=digest(src[end:]),source=digest(rebuilt))

def price(members):
    return sum(len(v)+len(k.encode())+4 for k,v in members.items())

def variant(packed,comment):
    check(digest(packed)==PACKED and packed[350:370]==DATE,'reference comment')
    return packed[:350]+comment+packed[370:]

def extract(w,zpaq,data):
    w.mkdir()
    (w/'d.zpaq').write_bytes(data)
    subprocess.run([zpaq,'x','d.zpaq','-threads','1'],cwd=w,check=True,
                   stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    src=(w/'d.cpp').read_bytes()
    check(digest(src)==CPP,'decoder changed')
    return src

def importer(w,archive,cal,zpaq):
    start=clock()
    w.mkdir()
    check(digest(archive.read_bytes())==ZIP,'transport')
    with zipfile.ZipFile(archive) as z:
        raw,packed=z.read('a'),z.read('d.zpaq')
    check(digest(raw)==DATA and digest(packed)==PACKED,'members')
    target=dict(cases(cal))['calgary-solid']
    ref=json.loads((HERE/'parsons.json').read_text())['audit']
    data,layout=payload(cal,raw,ref)
    src,graph=lift(extract(w/'ref',zpaq,packed))
    model=packed[18:343]
    check(digest(model)==MODEL,'model')
    (w/'model').write_bytes(model)
    (w/'d.cpp').write_bytes(src)
    rows=[]
    for label,comment in [('original',DATE),('size',b'48036'),('empty',b'')]:
        d=w/label
        member=variant(packed,comment)
        check(extract(d,zpaq,member)==src,'round trip')
        (d/'a').write_bytes(data)
        pair={'a':data,'d.zpaq':member}
        rows.append(dict(label=label,decoder=len(member),hash=digest(member),price=price(pair)))
    report=dict(layout=layout,graph=graph,source_packages=rows,target=digest(target),
                imported=digest(raw),model=digest(model),import_cost=elapsed(start))
    (w/'import.json').write_text(json.dumps(report,indent=2))
    print(rows,flush=True)

def regenerate(w,lib):
    start=clock()
    for name,expected in LIB.items():
        check(digest((lib/name).read_bytes())==expected,'expected ZPAQ 7.15')
    subprocess.run(['g++','-w','-std=c++17','-Dunix','-DNOJIT','-O0','-I',lib,
                    HERE/'inclusion_pack.cpp',lib/'libzpaq.cpp','-o',w/'pack'],check=True)
    return pack(w,w/'pack',start)

def pack(w,packer,start=None):
    start=start or clock()
    source=(w/'d.cpp').read_bytes()
    check(digest(source)==CPP and digest((w/'model').read_bytes())==MODEL,'pack input')
    rebuilt=subprocess.check_output([packer,DATE.decode()],cwd=w,input=source)
    check(digest(rebuilt)==PACKED,'arithmetic re-encoding')
    for name,comment in [('original',DATE),('size',b'48036'),('empty',b'')]:
        check(variant(rebuilt,comment)==(w/name/'d.zpaq').read_bytes(),'compressed member')
    return dict(regenerated=digest(rebuilt),pack_cost=elapsed(start))

def native(w):
    import lzma
    start=clock()
    check(digest((w/'d.cpp').read_bytes())==CPP,'unexpected source')
    subprocess.run(['g++','-Oz','-s','-std=c++17','-msse4.1','d.cpp','-o','d'],cwd=w,check=True)
    elf=(w/'d').read_bytes()
    check(elf[:5]==b'\x7fELF\x02' and elf[18:20]==b'\x3e\0','not x86-64')
    return dict(size=len(elf),xz=len(lzma.compress(elf)),sha=digest(elf),cost=elapsed(start))

def choose(d,profile):
    if profile=='linux-source':
        return min(d['source_packages'],key=lambda v:v['price'])
    if profile=='standalone':
        # The compiled probe consumes a separate file and uses shared libraries.
        # It must never enter the standalone portfolio.
        return None
    raise ValueError('unknown profile')

def validate(d):
    expected=json.loads((HERE/'parsons.json').read_text())['audit']
    layout=d['layout']
    check(d['target']==json.loads((HERE/'adaptive_reference.json').read_text())['output']
          and d['imported']==DATA and d['model']==MODEL and d['regenerated']==PACKED
          and d['graph']['source']==CPP,'pins')
    check(layout['header']==131 and layout['streams']==expected['sizes']
          and sum(layout['streams'])+131==547670 and sum(layout['decoded'])==3141622
          and layout['moved']==4928,'layout')
    rows=d['source_packages']
    check([x['label'] for x in rows]==['original','size','empty'],'coverage')
    for x,n in zip(rows,[20,5,0]):
        check(x['decoder']==13776+n and x['price']==547670+x['decoder']+15,'ledger')
    check([x['hash'] for x in rows]==[PACKED,
          '000ca83f9916447e951e73032a7bdc9310f270653bdf47e1ba0be6fa18df28ff',
          'f2825e83aaf6bcd6ade56fd2cad60a76f82fb8630b47220c054b01aa1ee76371']
          and choose(d,'linux-source')['price']==561461,'winner')
    check(d['native']['size']>13811 and d['native']['xz']>13811,'review budget')
    return dict(profile='linux-source',price=561461,standalone=None,
                fixed_payload_budget=13811,independent_encoder=False,fresh_replay=False)

def finish(w,d):
    d['result']=validate(d)
    (w/'inclusion.json').write_text(json.dumps(d,indent=2)+'\n')
    print(d['result'])

if __name__=='__main__':
    if len(sys.argv)==1:
        d=json.loads((HERE/'inclusion.json').read_text())
        check(validate(d)==d['result'],'result drift')
        print(d['result'])
    else:
        root,archive,cal,zpaq,lib=[Path(x).resolve() for x in sys.argv[1:]]
        importer(root,archive,cal,zpaq)
        d=json.loads((root/'import.json').read_text())
        d.update(regenerate(root,lib))
        d['native']=native(root)
        finish(root,d)
