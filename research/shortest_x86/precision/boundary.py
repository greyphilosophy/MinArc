"""Encode the orientation and interval endpoints through the actual teacher."""
from .search import (Path,run,require,sha,CTRL,INNER,TRACE,EVENTS,clock,elapsed,write,
                     parse_masks,prepare,image,outer,handoff,target,HERE,edit)
import tempfile,sys,json,re

def endpoints(src,mask,main,side):
    s=edit(src,0,0,main,side)
    def sub(a,b):
        nonlocal s
        require(s.count(a)==1,a)
        s=s.replace(a,b)
    if mask&3:
        guard={1:'fnu<10',2:'fnu>=10',3:'true'}[mask&3]
        sub('class Der{','static U3 prevDecision[2];\nclass Der{')
        sub('U3 b=post.forecast(pr)*2+1,mid=',f'''U3 &last=prevDecision[fnu>=10];
U3 flip=({guard})?last:0;
U3 b=(post.forecast(pr)^(flip*32767))*2+1,mid=''')
        sub('post.learn(y);pru();','if(predicted<0)y^=flip;last=y;\npost.learn(y);pru();')
    if mask&4:
        sub(' int col=0;', ' int col=0;U3 previous=0;')
        a=s.index('   if(k/(r/=(mt[i]+mmt[i]))')
        b=s.index('  col=b==10?',a)
        s=s[:a]+'''   U3 cut=previous?mmt[i]:mt[i];
   U3 changed=k/(r/=(mt[i]+mmt[i]))>=cut;
   previous^=changed;
   int &cell=previous?mmt[i]:mt[i];
   rd(changed*cut,cell);cell+=inc;
   b=previous?10:32;
  }
'''+s[b:]
    return s

def scan(base,corpus,cache,out):
    t=clock()
    raw,_=target(corpus)
    b=base.read_bytes()
    require(sha(b)==CTRL,'control')
    inner=handoff(b)
    require(sha(inner)==INNER,'baseline')
    masks=parse_masks(b[994:1098])
    forecast,events=[(cache/f).read_bytes() for f in ('forecast','events')]
    require(sha(forecast)==TRACE and sha(events)==EVENTS,'cache')
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        src=prepare(w)
        widths=bytes(map(int,re.search(r'widths\[\]=\{([^}]+)',src).group(1).split(',')))
        for f in ('trace','side'):
            run(w,'g++','-O3','-I',w,HERE/(f+'.cpp'),'-o',f+'.exe')
        setup=elapsed(t)
        for mask in (1,2,4,7):
            start=clock()
            sideinfo,_=run(w,'./side.exe','0',str(mask&4),input=raw+widths+events).splitlines()
            stats,domains=run(w,'./trace.exe',str(mask),'0',input=forecast).splitlines()
            main=(w/'main').read_bytes()
            side=(w/'side').read_bytes()
            encode=elapsed(start)
            payload=inner[25224:67805]+main+side+inner[-18275:]
            s=endpoints(src,mask,len(main),len(side))
            a=image(w,s,payload)
            for lag in (0,15):
                m=masks.copy()
                if lag:m[0]=32769
                elf,packed,digits=outer(w,a,payload[4800:],m)
                require(handoff(elf)==a,'handoff')
                row=dict(mask=mask,n=0,lag=lag,size=len(elf),hash=sha(elf),inner=sha(a),
                         loader=len(elf)-packed-digits-len(payload)+4804,digits=digits,packed=packed,
                         main=len(main),side=len(side),geo=37781,pic=18271)
                rows.append(row)
                if not lag:row.update(trace=json.loads(domains),encode_check=encode)
                if len(elf)<(out/'winner').stat().st_size:
                    (out/'winner').write_bytes(elf)
            rows[-1]['pair_cost']=elapsed(start)
            print(mask,len(main),len(side),rows[-1]['size'],flush=True)
            write(out/'boundary.json',dict(rows=rows,stats=json.loads(stats)+[json.loads(sideinfo)],
                  total=elapsed(t),setup=setup))

if __name__=='__main__':
    scan(*[Path(x).resolve() for x in sys.argv[1:]])
