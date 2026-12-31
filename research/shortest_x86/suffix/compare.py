"""Independent differential test against the reviewed public PPM definition."""
import json
from pathlib import Path
import subprocess
import sys
from .models import r, generate
from .screen import signals
from ..champions.geo import PIN


def compare(w,codec,path,expand=False):
    start=r.clock()
    w.mkdir()
    signals(path)
    text=codec.read_bytes().rstrip(b'\n')+b'\n\n'
    r.check(r.sha256(text).hexdigest()==PIN)
    i=text.index(b'struct Ppm {')
    j=text.index(b'\n};',i)+3
    header=text[i:j]
    if expand:
        r.check(header.count(b'capacity = 8100000;')==1)
        header=header.replace(b'capacity = 8100000;',b'capacity = 24780933;')
    (w/'reference.h').write_bytes(header)
    (w/'backoff.h').write_text(generate('epstein')[1])
    (w/'compare.cpp').write_text(r"""
#include <cstdio>
#include <algorithm>
#include <cassert>
#include <cstring>
#include <cmath>
using U=unsigned;
#include "reference.h"
#define PPM_UPDATE 1
#define PPM_DEPTH 10
#include "backoff.h"
static Ppm ref;
int main(){
    backoff::Model local{};
    U compared=0,differences=0,maxDelta=0,first=0;
    double a=0,b=0;
    unsigned short batch[8][16];
    for(U i=0;i<2252812;i++){
        assert(fread(batch,32,8,stdin)==8);
        if(ref.available+11>=ref.capacity)break;
        ref.predict();
        unsigned prefix=1;
        for(auto &x:batch){
            unsigned bit=x[0]&1;
            auto forecast=local.forecast();
            auto baseline=std::min(4095u,U(4096*ref.prob[2*prefix+1]/ref.prob[prefix]));
            a-=std::log2(((bit?baseline:4095-baseline)+.5)/4096.);
            b-=std::log2(((bit?forecast:4095-forecast)+.5)/4096.);
            if(forecast!=baseline){
                if(!differences)first=compared;
                ++differences;
                maxDelta=std::max(maxDelta,U(std::abs(int(baseline)-int(forecast))));
            }
            ++compared;
            prefix=2*prefix+bit;
            local.learn(bit);
        }
        ref.update(prefix-256);
        assert(ref.available==local.used);
    }
    printf("[%u,%u,%u,%u,%u,%.10f,%.10f]\n",compared,differences,maxDelta,first,ref.available,a,b);
}
""")
    subprocess.run(['g++','-O3','-ffp-contract=off','compare.cpp','-o','compare'],cwd=w,check=True)
    with path.open('rb') as tape:
        vals=json.loads(subprocess.check_output([w/'compare'],stdin=tape))
    result=dict(zip(('bits','different','max_delta','first','nodes','reference_loss','local_loss'),vals))
    result.update(source=PIN,expanded=expand,cost=r.elapsed(start))
    print(result)
    (w/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    compare(*(Path(s).resolve() for s in sys.argv[1:4]),expand=sys.argv[4:]==['expand'])
