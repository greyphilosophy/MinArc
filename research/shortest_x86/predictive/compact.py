"""Specialize the learned four-region rule with a fixed arithmetic payload."""
import json
from pathlib import Path
import resource
import sys
from .search import HERE, r, prepare, source, image, once, FIXED

FLAGS = ('','-fno-reorder-blocks','-fno-tree-loop-optimize','-fno-ipa-cp',
         '-fno-guess-branch-probability','-fno-tree-pre','-fno-tree-dominator-opts',
         '-fno-crossjumping','-fno-tree-ter','-fno-ipa-sra','-fno-early-inlining',
         '-fno-move-loop-invariants','-fno-tree-forwprop','-fno-code-hoisting',
         '-fno-tree-fre','-fno-tree-sink','-fno-tree-ch','-fno-tree-copy-prop',
         '-fno-tree-coalesce-vars','-fno-inline-small-functions')

def specialize(src,variant):
    if variant=='original':
        return src
    where,order,sign=variant
    key='((post.hist>>i)&255)' if where=='bit' else '(post.hist&255)'
    shift=('key<6?19:key<239?31:key==239?16:21' if order=='low' else
           'key==239?16:key>=240?21:key<6?19:31')
    rule=f'unsigned key={key}, shift={shift};'
    if where=='byte':
        src=once(src,'U8 c=0;\nfor(int i=0;i<8;i++){',rule+'\nU8 c=0;\nfor(int i=0;i<8;i++){')
        rule=''
    adjust=('raw<16384?raw+d:raw-d' if sign=='branch' else
            'raw+((raw>>14)?-d:d)')
    a=src.index('unsigned key=((post.hist>>i)&255);')
    b=src.index(',mid=',a)
    return src[:a]+rule+f"""
unsigned d=(raw*(32767-raw))>>shift;
U3 b=({adjust})*2+1"""+src[b:]


def menu():
    yield 'original',True,''
    for where in ('bit','byte'):
        for order in ('low','high'):
            for sign in ('branch','delta'):
                for columns in (True,False):
                    yield (where,order,sign),columns,''
    for flag in FLAGS[1:]:
        yield ('byte','low','delta'),True,flag


def trimmed():
    for variant in ('original',('bit','low','delta'),('byte','low','delta'),('byte','high','branch')):
        for columns in (True,False):
            for single in (False,True):
                yield variant,columns,single


def run(w,folder,mode):
    r.check(mode in ("plain","trim","control"))
    control=mode=="control"
    trim=mode!="plain"
    start=r.clock()
    w.mkdir()
    packet,masks=prepare(w,folder)
    report=json.loads((HERE/'results.json').read_text())
    key='base-columns' if control else 'full4-columns'
    row=next(z for z in report['rows'] if z['key']==key)
    plan=next(z for z in report['plans'] if z['name']=='full4')
    r.check(plan['k']==12 and plan['fold']==1 and plan['path']==[[6,8],[239,0],[240,64],[256,2]])
    base=(folder/(key+'.run')).read_bytes()
    r.check(r.sha256(base).hexdigest()==row['sha'])
    n=row['main']
    payload=r.handoff(base)[-(42267+n+22826):]
    r.check(payload[:42267]==packet[:42267] and payload[-22826:]==packet[-22826:])
    data=dict(payload=r.sha256(payload).hexdigest(),rows=[])
    for i,(variant,columns,flag) in enumerate(trimmed() if trim else menu()):
        if control and variant!="original":
            break
        t=r.clock()
        src=specialize(source(w,n,columns,None if control else plan),variant)
        if trim:
            if flag:
                src=once(src,"for (Init *f = initBegin; f != initEnd; f++)\n    (*f)();","(*initBegin)();")
            link=once((folder/'image.ld').read_text(),'*(.init_array*)','KEEP(*(.init_array*))')
            (w/'image.ld').write_text(link+'\nASSERT(initEnd-initBegin == 8, "expected one initializer")\n')
        opts=['-ffunction-sections','-fdata-sections'] if trim else flag.split()
        inner=image(w,src,payload,extra_flags=opts,gc=trim)
        elf,packed,count=r.outer(w,inner,payload[4800:],masks)
        blob=r.compact(elf,masks,count)
        r.check(len(blob)==FIXED+n+packed and r.handoff(blob)==inner)
        if i==0 and not trim:
            r.check(blob==base)
        rec=dict(id=i,variant=variant,columns=columns,flag=flag,packed=packed,
                 total=len(blob),sha=r.sha256(blob).hexdigest(),cost=r.elapsed(t))
        data['rows'].append(rec)
        if i==0 or len(blob)<data['best']['total']:
            data['best']=rec
            (w/'best.run').write_bytes(blob)
        data.update(cost=r.elapsed(start),peak=max(resource.getrusage(j).ru_maxrss for j in (0,-1)))
        (w/'compact.json').write_text(json.dumps(data,indent=2)+'\n')
        print(i,variant,columns,flag,len(blob),flush=True)
    return data['best']

if __name__=='__main__':
    run(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve(),sys.argv[1])
