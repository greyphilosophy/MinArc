"""Replay each distinct inner variant with the teacher replaced by pinned forecasts."""
from .boundary import endpoints
from .search import (Path,run,require,sha,CTRL,INNER,TRACE,EVENTS,clock,elapsed,write,
                     prepare,image,handoff,target,HERE,edit)
import tempfile,sys,json,re

def audit(base,corpus,cache,out):
    t=clock()
    raw,_=target(corpus)
    b=base.read_bytes()
    require(sha(b)==CTRL,'control')
    inner=handoff(b)
    require(sha(inner)==INNER,'baseline')
    forecast,events=[(cache/f).read_bytes() for f in ('forecast','events')]
    require(sha(forecast)==TRACE and sha(events)==EVENTS,'cache')
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        (w/'forecast').write_bytes(forecast)
        src=prepare(w)
        widths=bytes(map(int,re.search(r'widths\[\]=\{([^}]+)',src).group(1).split(',')))
        for f in ('trace','side'):
            run(w,'g++','-O3','-I',w,HERE/(f+'.cpp'),'-o',f+'.exe')
        for name in ('prices','boundary'):
            records=json.loads((out/(name+'.json')).read_text())['rows']
            require(len(records)==(27 if name=='prices' else 8),'incomplete')
            for r in records:
                if r['lag']!=15: continue
                start=clock()
                mask,n=r['mask'],r['n']
                width=n if mask else 8
                run(w,'./side.exe',str(width),str(mask&4),input=raw+widths+events)
                run(w,'./trace.exe',str(mask),str(width),input=forecast)
                main=(w/'main').read_bytes()
                side=(w/'side').read_bytes()
                payload=inner[25224:67805]+main+side+inner[-18275:]
                s=(edit(src,mask,n,len(main),len(side)) if name=='prices'
                   else endpoints(src,mask,len(main),len(side)))
                a=image(w,s,payload)
                require(sha(a)==r['inner'],'regenerated image')
                fast=image(w,s,payload,True)
                (w/'check').write_bytes(fast)
                (w/'check').chmod(0o700)
                decode=clock()
                data=run(w,'./check')
                require(data==raw,'corpus replay')
                rows.append(dict(mask=mask,n=n,inner=sha(a),output=sha(data),
                                 decode=elapsed(decode),total=elapsed(start)))
                print(mask,n,rows[-1]['total']['cpu'],flush=True)
                write(out/'replays.json',dict(rows=rows,total=elapsed(t)))

if __name__=='__main__':
    audit(*[Path(x).resolve() for x in sys.argv[1:]])
