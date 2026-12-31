"""Anneal the parameters of two regularized least-squares seismic filters."""
import json
import math
import random
import subprocess
import sys
from pathlib import Path
from . import bank
from .bank import r

FIT = """
struct Fit {
    double x[28],gram[28][28],rhs[28],beta[28];
    double predict(int n){
        double y=0;
        for(int i=0;i<n;i++)y+=x[i]*beta[i];
        return y;
    }
    void train(double y,double,int n,double gamma){
        for(int i=0;i<n;i++){
            rhs[i]=gamma*rhs[i]+x[i]*y;
            for(int j=0;j<n;j++)gram[i][j]=gamma*gram[i][j]+x[i]*x[j];
        }
        for(int s=0;s<SWEEPS;s++)for(int i=0;i<n;i++){
            double z=rhs[i];
            for(int j=0;j<n;j++)if(j!=i)z-=gram[i][j]*beta[j];
            beta[i]=z/(gram[i][i]+RIDGE);
        }
        for(int j=n-1;j>0;j--)x[j]=x[j-1];
        x[0]=y;
    }
};
"""


def header(args):
    src=bank.spec((2,16,2))
    src=src.replace('Predictor pred{},other{};', 'Fit pred{},other{};')
    src='\n'.join(line for line in src.splitlines()
                  if 'pred.P[' not in line and 'other.P[' not in line)
    src=src.replace('static double alt, spread, mix;',FIT+'''
static double alt, spread, mix, cmScale[16];
static unsigned state;
''')
    src=src.replace('return U(a+(double(b)-a)*mix);','''
    double p=a+(double(b)-a)*mix;
    if(CM){
        double width=cmScale[state]+1;
        p+=(baseCut(i,0,width)-p)/CM;
    }
    return U(p);''')
    src=src.replace('alt=other.predict(2);','alt=other.predict(SMALL);')
    src=src.replace('other.train(expand(value),alt,2,0.9375);','''
        double mag=magnitude(expand(value));
        cmScale[state]+=.125*(mag-cmScale[state]);
        state=(31-__builtin_clz(1u+unsigned(mag)))&15;
        other.train(expand(value),alt,SMALL,1.-1./MEMORY);''')
    src=src.replace('k=span.order;decay=1.-1./span.memory;',
                    'k=LARGE;decay=1.-1./LONGMEM;')
    names='SMALL LARGE MEMORY LONGMEM RIDGE SWEEPS CM'.split()
    if args is None:
        return 'static int '+','.join(names)+';\n'+src
    return ''.join(f'#define {key} {v}\n' for key,v in zip(names,args,strict=True))+src


def search(w,geo):
    w.mkdir()
    start=r.clock()
    r.reader_inputs(w)
    (w/'composition.h').write_text(header(None))
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    (w/'probe.cpp').write_text('#include <cstdio>\n#include <cstdlib>\n'+flags+"""
#define ENCODE_REGION
#include "composition.h"
int main(int argc,char** argv){
 if(argc!=8)return 1;
 int i=1;
 for(int *v:{&SMALL,&LARGE,&MEMORY,&LONGMEM,&RIDGE,&SWEEPS,&CM})*v=atoi(argv[i++]);
 unsigned char src[102400];
 if(fread(src,1,sizeof src,stdin)!=sizeof src)return 1;
 geo::run(src,nullptr);
}
""".replace('#define ENCODE_REGION','#include <initializer_list>\n#define ENCODE_REGION'))
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',r.X,'probe.cpp','-o','probe'],cwd=w,check=True)
    raw=geo.read_bytes()
    rng=random.Random(511909)
    choices=[[2,3,4,6,8],[8,12,16,20,24,28],[4,8,16,32],[32,64,128,256],
             [1<<k for k in (12,16,18,20,22,24,26)],[1,2,4,8],[0,8,32,128,512]]
    cur=(2,20,16,128,4194304,2,128)
    seen={}
    def evaluate(p):
        if p not in seen:
            out=subprocess.check_output([w/'probe',*map(str,p)],input=raw)
            seen[p]=len(out)
        return seen[p]
    for j in range(180):
        pos=rng.randrange(len(cur))
        x=list(cur)
        x[pos]=rng.choice(choices[pos])
        trial=tuple(x)
        if evaluate(trial)-evaluate(cur)<=-max(1,90*(.97**j))*math.log(1-rng.random()):
            cur=trial
    best=min(seen,key=seen.get)
    for cm in choices[-1]:
        evaluate(best[:-1]+(cm,))
    best=min(seen,key=seen.get)
    report=dict(trials=list(seen.items()),best=best,size=seen[best],cost=r.elapsed(start))
    (w/'anneal.json').write_text(json.dumps(report)+'\n')
    print(best,seen[best],flush=True)




def link(w,geo,control):
    start=r.clock()
    trial=json.loads((w/'anneal.json').read_text())
    model=header(trial['best'])
    data=bank.stream(w,None,geo.read_bytes(),model)
    r.check(len(data)==trial['size'])
    elf=control.read_bytes()
    r.check(r.sha256(elf).hexdigest()==bank.ANCHOR)
    payload=data+r.handoff(elf)[-(496323+22826):]
    (w/'adaptive_expert.h').write_text(bank.synthesize('control'))
    src=r.decoder(w,496323,False).replace('cursor=42581;',f'cursor={len(data)};')
    src=src.replace('packet+538904','packet+'+str(len(data)+496323))
    inner=r.image(w,src,payload)
    digits=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks=r.parse_masks(bytes.fromhex(digits['digits']))
    elf,packed,count=r.outer(w,inner,payload[4800:],masks)
    elf=r.compact(elf,masks,count)
    r.check(r.handoff(elf)==inner)
    trial.update(total=len(elf),packed=packed,sha=r.sha256(elf).hexdigest(),link=r.elapsed(start))
    (w/'seidel.json').write_text(json.dumps(trial)+'\n')
    print(trial['total'])


if __name__=='__main__':
    folder,samples,control=(Path(p).resolve() for p in sys.argv[1:])
    search(folder,samples)
    link(folder,samples,control)
