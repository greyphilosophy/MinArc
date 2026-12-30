"""Cold path. Derive the complete causal predictor cache from the pinned reader."""
from pathlib import Path
import hashlib
import subprocess as sp
import sys
import tempfile
from ..search import INNER,sha,target,clock,elapsed,write,require,FRONT,TAIL,diagnostic
from .build import checkpoint,compile_reader
from .plan import SRC, N, BASE, LEVELS, SIGNALS, change

LOGGER = r"""
static unsigned short records[4096][16], levels[4096];
static unsigned logged;
static void flush_trace(){
    auto send=[](const void *src,long bytes){
        const B *p=(const B*)src;
        while(bytes>0){
            long n;
            asm volatile("syscall":"=a"(n):"a"(1L),"D"(2L),"S"(p),"d"(bytes):"rcx","r11","memory");
            if(n==-4)continue;
            if(n<=0)exit(6);
            bytes-=n;p+=n;
        }
    };
    send(records,32*logged);
    send(levels,2*logged);
    logged=0;
}
"""

def regenerate(cache,control,cal,reader):
    start=clock()
    cache.mkdir()
    raw,_=target(cal)
    b=control.read_bytes()
    require(sha(b)==BASE,'control')
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        d=Path(tmp).resolve()
        inner=diagnostic(d,b[986:1086],b[1086:-TAIL],b[-TAIL:],'9e-11',False,None)
        require(sha(inner)==INNER,'reader')
        s,table=reader
        s=change(s,'#include "expert.h"',LOGGER+'\n#include "expert.h"')
        s=change(s,'return Expert::forecast(f);',
                 'for(int i=0;i<16;i++)records[logged][i]=f[i];return Expert::forecast(f);')
        s=change(s,'post.learn(y);pru();',
                 'records[logged][0]|=y;if(++logged==4096)flush_trace();post.learn(y);pru();')
        s=change(s,'  for (Z i = 0; i < sizeof output;', '  flush_trace();\n  for (Z i = 0; i < sizeof output;')
        h=change((SRC/'expert.h').read_text(),'stretchOdds(ppm.forecast())',
                 'stretchOdds(levels[logged]=ppm.forecast())')
        compile_reader(d,inner[FRONT:],s,h,table)
        build=elapsed(start)
        print('trace build',build,flush=True)
        with (d/'trace').open('wb') as trace:
            out=sp.check_output(['./inner'],cwd=d,stdin=sp.DEVNULL,stderr=trace,env={})
        require(out==raw and (d/'trace').stat().st_size==34*N,'reference output')
        with (d/'trace').open('rb') as log, (cache/'signals').open('xb') as sig, (cache/'levels').open('xb') as lvl:
            for i in range(0,N,4096):
                n=min(4096,N-i)
                sig.write(log.read(32*n))
                lvl.write(log.read(2*n))
        for k,digest in [('signals',SIGNALS),('levels',LEVELS)]:
            with (cache/k).open('rb') as f:
                require(hashlib.file_digest(f,'sha256').hexdigest()==digest,k)
    result=dict(output=sha(out),signals=SIGNALS,levels=LEVELS,build=build,time=elapsed(start))
    write(cache/'capture.json',result)
    print(result,flush=True)

if __name__=='__main__':
    regenerate(*map(Path,sys.argv[1:4]),checkpoint(sys.argv[4]))
