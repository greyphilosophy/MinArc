"""Synthesize a short RLS fallback and mix its cell masses before ANS coding."""
import json
import subprocess
import sys
from pathlib import Path
from ..sharing import run as r
from ..sharing.experts import synthesize

ANCHOR="0fd507cecf2ec2902b5c21814238b046a96fe334e8a1005fc216c463cfdded6c"
MENU=[(0,0,0)]+[(k,m,t) for k in (2,6,12) for m in (4,16) for t in (0,1,2)]


def spec(plan):
    k,m,t=plan
    r.check(plan in MENU)
    src=(r.X/'composition.h').read_text()
    if not k:
        return src
    src=src.replace('static U cut(', 'static U baseCut(')
    src=src.replace('struct Direct {', '''
static double alt, spread, mix;
static U cut(int i,double mean,double scale){
    U a=baseCut(i,mean,scale),b=baseCut(i,alt,spread);
    return U(a+(double(b)-a)*mix);
}
struct Direct {''')
    src=src.replace('Predictor pred{};', 'Predictor pred{},other{};')
    src=src.replace('pred={};','''pred={};other={};mix=.25;spread=1024;
    for(int j=0;j<SHORT;j++)other.P[j][j]=1./(1u<<GEO_PRIOR);''')
    learn=['', 'mix=.015625+.96875*(mix+.35*(mix*b/((1-mix)*a+mix*b)-mix));',
           'mix=.015625+.96875*mix*b/((1-mix)*a+mix*b);'][t]
    src=src.replace('value=dist.sample(value,mean,width);','''
        alt=other.predict(SHORT);
        value=dist.sample(value,mean,width);
        double a=baseCut(value+1,mean,width)-baseCut(value,mean,width);
        double b=baseCut(value+1,alt,spread)-baseCut(value,alt,spread);
        '''+learn+'''
        double residual=magnitude(expand(value)-alt);
        spread+=((residual<spread*8?residual:spread*8)-spread)*.25;
        if(spread<1)spread=1;
        other.train(expand(value),alt,SHORT,DECAY);''')
    return src.replace('SHORT',str(k)).replace('DECAY',str(1-1/m))


def stream(w,plan,raw,custom=None):
    (w/'composition.h').write_text(spec(plan) if custom is None else custom)
    root=(w/'reader').read_text()
    flags=root[:root.index('#include "composition.h"')].replace('#include "patch.h"','')
    cpp='#include <cstdio>\n'+flags+'''
#include "composition.h"
int main(){
    unsigned char src[102400]={},buf[110000]={};
#ifdef ENCODE_REGION
    if(fread(src,1,sizeof src,stdin)!=sizeof src)return 1;
#else
    if(!fread(buf,1,sizeof buf,stdin))return 1;
#endif
    geo::run(src,buf);
#ifndef ENCODE_REGION
    fwrite(src,1,sizeof src,stdout);
#endif
}
'''
    (w/'bank.cpp').write_text(cpp)
    data=raw
    for flags in (['-DENCODE_REGION'],[]):
        subprocess.run(['g++','-O3','-ffp-contract=off','-I',r.X,*flags,
                        'bank.cpp','-o','bank'],cwd=w,check=True)
        out=subprocess.check_output([w/'bank'],input=data)
        if flags:
            data=out
        else:
            r.check(raw==out)
    return data


def bench(w,control,geo):
    t=r.clock()
    w.mkdir()
    r.reader_inputs(w)
    raw=geo.read_bytes()
    elf=control.read_bytes()
    r.check(r.sha256(elf).hexdigest()==ANCHOR)
    inner=r.handoff(elf)
    packet=inner[-(42581+496323+22826):]
    (w/'adaptive_expert.h').write_text(synthesize('control'))
    digits=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks=r.parse_masks(bytes.fromhex(digits['digits']))
    rows=[]
    for plan in MENU:
        start=r.clock()
        data=stream(w,plan,raw)
        if plan[0]==0:
            r.check(data==packet[:42581])
        payload=data+packet[42581:]
        row=dict(plan=plan,geo=len(data),cost=r.elapsed(start))
        rows.append(row)
        print(plan,len(data),flush=True)
        (w/'grid.json').write_text(json.dumps(rows,indent=2))
        (w/str(len(rows)-1)).write_bytes(payload)
    # One finalist per update schedule plus the exact control.
    for i in [0]+[min((j for j in range(1,len(rows)) if MENU[j][2]==mode),
                      key=lambda j:rows[j]['geo']) for mode in range(3)]:
        start=r.clock()
        (w/'composition.h').write_text(spec(MENU[i]))
        data=(w/str(i)).read_bytes()
        n=rows[i]['geo']
        src=r.decoder(w,496323,False).replace('cursor=42581;',f'cursor={n};')
        src=src.replace('packet+538904','packet+'+str(n+496323))
        inner=r.image(w,src,data)
        elf,packed,count=r.outer(w,inner,data[4800:],masks)
        elf=r.compact(elf,masks,count)
        r.check(r.handoff(elf)==inner)
        digest=r.sha256(elf).hexdigest()
        if not i:
            r.check(digest==ANCHOR)
        rows[i].update(packed=packed,size=len(elf),sha=digest,link=r.elapsed(start))
        print(i,len(elf),flush=True)
        (w/f'{i}.run').write_bytes(elf)
    (w/'bank.json').write_text(json.dumps(dict(rows=rows,cost=r.elapsed(t)),indent=2)+'\n')


if __name__=='__main__':
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
