"""Use dormant order/memory bytes on header spans to select reset parameters."""
import json
from pathlib import Path
import subprocess
import sys
from .build import bank, price_pair, project, r, setup
from .search import SEED


def spec(mode):
    src=(r.X/'composition.h').read_text()
    r.check(mode in (1,2,3))
    if mode&1:
        src=src.replace('double width=1024;', 'double width=1024; int prior=GEO_PRIOR;')
        src=src.replace('++record;', '++record;prior=span.order;')
        src=src.replace('1u<<GEO_PRIOR','1u<<prior')
    if mode&2:
        src=src.replace('scale=8192;width=1024;', 'scale=8192;width=1u<<span.memory;')
    return src


def generate(w,spans,raw):
    # Report separate losses between successive resets. Keep the ANS pass
    # out of the proxy and restore the real coder before every link.
    header=spec(3).replace('struct Direct {','static double loss[25]; static int rec;\nstruct Direct {')
    header=header.replace('++record;', 'rec=++record;')
    header=header.replace('q[count++]={a,f};','loss[rec]+=28-__builtin_log2(double(f));')
    (w/'composition.h').write_text(header)
    inc=w/'learned.inc'
    inc.write_text(inc.read_text().replace('constexpr',''))
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    cpp='#include <cstdio>\n#define ENCODE_REGION\n'+flags+"""
#include <cmath>
#define fwrite(...) ((void)0)
#include "composition.h"
using namespace geo;
int main(){
    static B raw[102400];
    if(fread(raw,1,sizeof raw,stdin)!=sizeof raw)return 1;
    for(int p=8;p<=30;p++)
        for(int b=0;b<=20;b++){
            for(auto &s:plan)if(s.length<0){s.order=p;s.memory=b;}
            for(double &v:loss)v=0;
            run(raw,nullptr);
            printf("%d %d",p,b);
            for(double v:loss)printf(" %.9f",v);
            puts("");
        }
}
"""
    (w/'probe.cpp').write_text(cpp)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,'-I',r.X,
                    'probe.cpp','-o','probe'],cwd=w,check=True)
    rows=subprocess.check_output([w/'probe'],input=raw).splitlines()
    losses={}
    for line in rows:
        p,b,*values=line.split()
        r.check(len(values)==25)
        losses[int(p),int(b)]=list(map(float,values))
    r.check(len(losses)==483)
    for mode in (1,2,3):
        options=[k for k in losses if (mode&1 or k[0]==22) and (mode&2 or k[1]==10)]
        for common in (True,False):
            plan=[]
            i=0
            gain=0.
            for n,a,b in spans:
                if n<0:
                    p,h=min(options,key=lambda k:sum(losses[k]) if common else losses[k][i])
                    gain+=losses[22,10][i]-losses[p,h][i]
                    a,b=p if mode&1 else 0,h if mode&2 else 0
                    i+=1
                plan.append([n,a,b])
            yield mode,common,plan,gain


def headers(w,large,seed,cal):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    spans=json.loads(large.read_text())['schedules'][4]
    raw=(cal/'geo').read_bytes()
    project.bind(w,spans)
    reader=w/'reader'
    reader.write_text(reader.read_text().replace('#define ORDER 28','#define ORDER 64'))
    options=list(generate(w,spans,raw))
    print([(m,c,g/8) for m,c,s,g in options],flush=True)
    report=dict(screen=r.elapsed(start),options=options,rows=[])
    for idx,(mode,common,plan,gain) in enumerate(options):
        project.bind(w,plan)
        reader.write_text(reader.read_text().replace('#define ORDER 28','#define ORDER 64'))
        data=bank.stream(w,(0,0,0),raw,spec(mode))
        price_pair(w, packet, data, report, start, 'headers.json',
                   plan=SEED, index=idx)


if __name__=='__main__':
    headers(*(Path(x).resolve() for x in sys.argv[1:]))
