"""Re-evaluate the independent record choices under the refitted global model."""
import json
from pathlib import Path
import sys
import subprocess

from .cross import GROUPS
from .global_fit import configure
from .build import bank, price_pair, r, setup
from .search import SEED


def records(spans):
    groups=[]
    for span in spans:
        if span[0]<0:
            groups.append([])
        groups[-1].append(tuple(span))
    return list(map(tuple,groups))


def choices(grids,losses):
    families=[records(s) for s in grids]
    r.check(len(families)==len(losses)==24)
    for rent,extra in ((0,0),(14,1),(18,2),(23,3),(24,4),(26,5),(30,6),(32,8)):
        plan=[]
        for i in range(25):
            def cost(j):
                spans=families[j][i][1:]
                unusual=sum((n%16!=0)+(k%2!=0)+(m&(m-1)!=0) for n,k,m in spans)
                return losses[j][i]+rent*len(spans)+extra*unusual
            k=min(range(len(families)),key=cost)
            plan.extend(families[k][i])
        yield plan


def run(w,root,seed,cal):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    raw=(cal/'geo').read_bytes()
    grids=[s for group in GROUPS for s in json.loads((root/group/'combined.json').read_text())['schedules']]
    global_fit=json.loads((root/'global/global.json').read_text())
    params=tuple(map(int,global_fit['trajectory'][-1][1:]))
    header=configure(w,grids[0],params,64)
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    header=header.replace('struct Direct {','static double loss[25]; static int rec;\nstruct Direct {')
    header=header.replace('++record;', 'rec=++record;')
    header=header.replace('q[count++]={a,f};','loss[rec]+=28-__builtin_log2(double(f));')
    header=header.replace('for(auto span:plan){','for(int t=0;t<countPlan;t++){auto span=plan[t];')
    (w/'composition.h').write_text(header)
    (w/'learned.inc').write_text('static Span plan[125]; static int countPlan;\n')
    cpp='#include <cstdio>\n#define ENCODE_REGION\n'+flags+"""
#include <cmath>
#define fwrite(...) ((void)0)
#include "composition.h"
using namespace geo;
int main(){
    static B raw[102400];
    if(fread(raw,1,sizeof raw,stdin)!=sizeof raw)return 1;
    while(scanf("%d",&countPlan)==1){
        if(countPlan<1||countPlan>125)return 2;
        for(int i=0;i<countPlan;i++){
            auto &s=plan[i];
            if(scanf("%hd%hhu%hhu",&s.length,&s.order,&s.memory)!=3)return 3;
        }
        for(auto &v:loss)v=0;
        run(raw,nullptr);
        for(double v:loss)printf("%.9f ",v);
        puts("");
    }
}
"""
    (w/'score.cpp').write_text(cpp)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,'-I',r.X,
                    'score.cpp','-o','score'],cwd=w,check=True)
    text=''.join(str(len(s))+' '+' '.join(str(x) for a in s for x in a)+'\n' for s in grids)
    out=subprocess.check_output([w/'score'],input=raw+text.encode())
    losses=[list(map(float,row.split())) for row in out.splitlines()]
    plans=list(dict.fromkeys(tuple(x) for x in choices(grids,losses)))
    report=dict(params=params,screen=r.elapsed(start),losses=losses,rows=[],schedules=plans)
    for idx,spans in enumerate(plans):
        header=configure(w,spans,params,64)
        data=bank.stream(w,(0,0,0),raw,header)
        price_pair(w, packet, data, report, start, 'pool.json',
                   plan=SEED, index=idx)


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
