"""Fit global priors after changing the segment boundaries and model order."""
import json
from pathlib import Path
import subprocess
import sys
from .build import bank, price_pair, project, r, setup, validate
from .search import SEED

KEYS=('GEO_PRIOR','GEO_TENTHS','GEO_MEMORY','GEO_CAP')
DEFAULT=(22,30,6,8,10)


def configure(w,spans,params,order):
    validate(spans, order)
    r.check(len(params)==5 and all(type(x) is int and a <= x <= b
            for x,a,b in zip(params,(8,16,2,2,0),(30,48,20,25,20))))
    project.bind(w,spans)
    r.check(max(s[1] for s in spans)<=order<=64)
    path=w/'reader'
    text=path.read_text().replace('#define ORDER 28',f'#define ORDER {order}')
    for key,x,y in zip(KEYS,DEFAULT,params):
        old=f'#define {key} {x}\n'
        r.check(text.count(old)==1)
        text=text.replace(old,f'#define {key} {y}\n')
    path.write_text(text)
    src=(w/'composition.h').read_text()
    r.check(src.count('width=1024;')==2)
    return src.replace('width=1024;',f'width={1<<params[4]};')


def fit(w,spans,raw):
    src=configure(w,spans,DEFAULT,64)
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    src=src.replace('struct Direct {','static double bits;\nstruct Direct {')
    src=src.replace('q[count++]={a,f};','bits+=28-__builtin_log2(double(f));')
    src=src.replace('width=1024;','width=1u<<params[4];')
    for i,key in enumerate(KEYS):
        src=src.replace('#ifdef '+key,'#if 1').replace(key,f'params[{i}]')
    (w/'composition.h').write_text(src)
    cpp='#include <cstdio>\n#define ENCODE_REGION\n'+flags+"""
#include <cmath>
static int params[]={22,30,6,8,10};
#define fwrite(...) ((void)0)
#include "composition.h"
using namespace geo;
static B raw[102400];
double score(){
    bits=0;
    run(raw,nullptr);
    return bits;
}
int main(){
    if(fread(raw,1,sizeof raw,stdin)!=sizeof raw)return 1;
    int lo[]={8,16,2,2,0},hi[]={30,48,20,25,20};
    for(int pass=0;pass<3;pass++)for(int j:{0,4,1,2,3}){
        int choice=params[j];
        double best=score();
        for(int x=lo[j];x<=hi[j];x++){
            params[j]=x;
            double t=score();
            if(t<best){best=t;choice=x;}
        }
        params[j]=choice;
        printf("%.8f",best);
        for(int v:params)printf(" %d",v);
        puts("");
    }
}
"""
    (w/'fit.cpp').write_text('#include <initializer_list>\n'+cpp)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,'-I',r.X,
                    'fit.cpp','-o','fit'],cwd=w,check=True)
    out=subprocess.check_output([w/'fit'],input=raw)
    return [list(map(float,line.split())) for line in out.splitlines()]


def family(report):
    trajectory=report['trajectory']
    models=list(dict.fromkeys(tuple(map(int,x[1:])) for x in trajectory))
    return [(p,64) for p in models]+[(models[-1],k) for k in (42,44,48,56)]


def run(w,grid,seed,cal):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    spans=json.loads(grid.read_text())['schedules'][4]
    raw=(cal/'geo').read_bytes()
    trajectory=fit(w,spans,raw)
    print(trajectory,flush=True)
    report=dict(trajectory=trajectory,screen=r.elapsed(start),rows=[])
    for params,order in family(report):
        header=configure(w,spans,params,order)
        data=bank.stream(w,(0,0,0),raw,header)
        price_pair(w, packet, data, report, start, 'global.json',
                   plan=SEED, params=params, order=order)


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
