"""Rebuild and verify a trusted nested Calgary candidate, substituting two checked traces.

Run python tracecheck.py out/base CACHE CALGARY [--out NEW_JSON].
Only the instrumented test program sees the cached files. No output from
the reference corpus or the trace labels is used in arithmetic decisions.
The teacher and PPM trace producers remain trusted premises.
"""
import argparse, hashlib, json, os, subprocess as sp, tempfile
from pathlib import Path
import link, replay
from bench import clock, elapsed

ROOT = Path(__file__).resolve().parent
SRC = ROOT/'src'
N = 18022496
TRACES = {
    'signals': (32*N, 'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'),
    'levels': (2*N, '38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a'),
}
INJECT = r"""
#define CACHED_PPM 1
constexpr unsigned traceN=18022496;
static const unsigned short *levels,*signals;
static unsigned cursorPPM,tracePos;
static const unsigned short *mapTrace(long fd,long bytes){
    register long r10 asm("r10")=2L,r8 asm("r8")=fd,r9 asm("r9")=0;
    long base;
    asm volatile("syscall" : "=a"(base)
        : "a"(9L),"D"(0L),"S"(bytes),"d"(1L),"r"(r10),"r"(r8),"r"(r9)
        : "rcx","r11","memory");
    if(base<0)exit(8);
    return (const unsigned short *)base;
}
#include "expert.h"
struct ExpertView: Expert {
    unsigned forecast(int){
        if(tracePos>=traceN || cursorPPM!=tracePos)exit(9);
        const H *row=signals+16*tracePos;
        H f[16];
        f[0]=row[0]&~1u;
        for(int j=1;j<16;j++)f[j]=row[j];
        if((f[6]>>8)!=(unsigned)fnu)exit(10);
        return Expert::forecast(f);
    }
};
"""

def instrument(source, fd):
    i=source.index('#include "expert.h"')
    j=source.index('class Der{',i)
    code=source[:i]+INJECT+source[j:]
    code=link.replace_one(code,'cursor=42581; Der e;',
       f'signals=mapTrace(0,traceN*32); levels=mapTrace({fd},traceN*2); cursor=42581; Der e;')
    code=link.replace_one(code,'post.learn(y);pru();',
       'if(y!=(signals[16*tracePos]&1))exit(11); post.learn(y); ++tracePos;')
    return link.replace_one(code,'  for (Z i = 0; i < sizeof output;)',
       '  if(tracePos!=traceN || cursorPPM!=traceN || cursor>(bbStart-packet)+4)exit(12);\n'
       '  for (Z i = 0; i < sizeof output;)')

def measure(t):
    x=elapsed(t)
    x['cpu']=round(x['user']+x['system'],6)
    return x

def verify(folder,cache,corpus):
    t=clock()
    folder,cache,corpus=map(Path,(folder,cache,corpus))
    files,expected=replay.reference(corpus,ROOT/'calgary.sha256')
    row=json.loads((folder/'row.json').read_text())
    inner=(folder/'inner').read_bytes()
    check=replay.require
    check(link.sha(inner)==row['inner'] and link.sha((folder/'winner.run').read_bytes())==row['sha'],'file digests')
    packet=inner[row['front']:]
    check(len(packet)==42581+row['main']+23977 and link.sha(packet[42581:-23977])==row['stream'],'packet')
    source=(folder/'decoder.cpp').read_text()
    expert=(folder/'expert.h').read_text()
    with tempfile.TemporaryDirectory() as tmp, (cache/'signals').open('rb') as signals, (cache/'levels').open('rb') as levels:
        d=Path(tmp)
        for f,name in [(signals,'signals'),(levels,'levels')]:
            size,sha=TRACES[name]
            check(os.fstat(f.fileno()).st_size==size and hashlib.file_digest(f,'sha256').hexdigest()==sha,name)
            f.seek(0)
        (d/'expert.h').write_text(expert)
        (d/'payload').write_bytes(packet)
        def cmd(*args):sp.run(args,cwd=d,check=True)
        setup=measure(t)
        t1=clock()
        cmd('gcc','-c',SRC/'packet.S','-o','packet.o')
        def compile_decoder(s,flags):
            (d/'decoder.cpp').write_text(s)
            cmd('g++','-I',SRC,*flags,'-c','decoder.cpp','-o','decoder.o')
            cmd('ld','--build-id=none','-T',SRC/'image.ld','decoder.o','packet.o','-o','test')
        compile_decoder(source,link.FLAGS)
        check(link.strip(d/'test')==inner,'decoder source does not rebuild the measured image')
        binding=measure(t1)
        t2=clock()
        compile_decoder(instrument(source,levels.fileno()),link.FLAGS+['-O3','-ffp-contract=off'])
        build=measure(t2)
        t3=clock()
        data=sp.check_output(['./test'],cwd=d,stdin=signals,env={},pass_fds=(levels.fileno(),),timeout=1200)
        decode=measure(t3)
        check(data==expected,'target mismatch')
        for entry in files:
            i,n=entry['offset'],entry['size']
            check(link.sha(data[i:i+n])==entry['sha256'],entry['name'])
    return dict(mode='trace-assisted',standalone=False,elf=row['sha'],inner=row['inner'],stream=row['stream'],
                output=link.sha(data),bytes=len(data),files=files,decisions=N,verified_traces=TRACES,
                setup=setup,binding=binding,build=build,decode=decode,total=measure(t))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for x in ['folder','cache','corpus']:parser.add_argument(x,type=Path)
    parser.add_argument('--out',type=Path)
    a=parser.parse_args()
    result=json.dumps(verify(a.folder,a.cache,a.corpus),indent=2)+'\n'
    if a.out:
        with a.out.open('x') as f:f.write(result)
    print(result,end='')
