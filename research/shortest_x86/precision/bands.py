"""Generate line intervals using existing decoded columns and visible words."""
from .search import (Path,run,require,sha,CTRL,INNER,EVENTS,TRACE,clock,elapsed,write,
                     parse_masks,prepare,image,outer,handoff,target,HERE,edit)
import tempfile,sys,re

def bench(base,corpus,cache,out):
    start=clock()
    raw,manifest=target(corpus)
    b=base.read_bytes()
    require(sha(b)==CTRL,'control')
    inner=handoff(b)
    require(sha(inner)==INNER,'inner')
    forecast,events=[(cache/f).read_bytes() for f in ('forecast','events')]
    require(sha(forecast)==TRACE and sha(events)==EVENTS,'cache')
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        src=prepare(w)
        widths=bytes(map(int,re.search(r'widths\[\]=\{([^}]+)',src).group(1).split(',')))
        run(w,'g++','-O3',HERE/'bands.cpp','-o','bands')
        scores=run(w,'./bands',input=raw+widths+events)
        rows=[tuple(map(int,l.split())) for l in scores.splitlines()]
        rules=[min([r for r in rows if r[0]==i],key=lambda r:r[-1]) for i in range(3)]
        require(rules==[(0,10,5,13,63,4573),(1,0,2,6,16,4555),(2,16,0,3,33,4555)],'rules')
        side=(w/'side2').read_bytes()
        require((w/'side0').read_bytes()==inner[564562:-18275] and len(side)==4555,'side')
        screen=elapsed(start)
        masks=parse_masks(b[994:1098])
        masks[0]=32769
        old='min(100,col+w*(fnu==1?2:4)/4)/(fnu==1?5:3)'
        require(src.count(old)==1,'template')
        forms=[old,'min(100,col+(fnu==1?2:w))/(fnu==1?6:3)',
               '(fnu==1?min(100,col+2)/6:min(100,col+w)/3)',
               'min(100,col+(fnu==1?2:w))/3/(fnu==1?2:1)']
        prices=[]
        (w/'forecast').write_bytes(forecast)
        for i,form in enumerate(forms):
            t=clock()
            packet=inner[564562:-18275] if not i else side
            payload=inner[25224:564562]+packet+inner[-18275:]
            s=edit(src.replace(old,form),0,0,496757,len(packet))
            a=image(w,s,payload)
            elf,p,d=outer(w,a,payload[4800:],masks)
            require(handoff(elf)==a,'native handoff')
            if not i:require(sha(elf)=='d730bf399b08cf97e5e3f866e3d736bfb21d91b86423e69332dbbd9eafd217a3','control rebuild')
            (out/str(i)).write_bytes(elf)
            prices.append(dict(form=form,side=len(packet),packed=p,size=len(elf),hash=sha(elf),inner=sha(a),cost=elapsed(t)))
            print(i,prices[-1],flush=True)
        k=min(range(len(prices)),key=lambda i:prices[i]['size'])
        s=edit(src.replace(old,forms[k]),0,0,496757,len(side))
        require(k>0,'new winner')
        t=clock()
        fast=image(w,s,payload,True)
        (w/'check').write_bytes(fast)
        (w/'check').chmod(0o700)
        require(run(w,'./check')==raw,'full replay')
        write(out/'bands.json',dict(rows=prices,winner=k,manifest=manifest,output=sha(raw),
              rules=rules,trials=len(rows),screen=screen,replay=elapsed(t),total=elapsed(start)))
if __name__=='__main__':
    bench(*[Path(x).resolve() for x in sys.argv[1:]])
