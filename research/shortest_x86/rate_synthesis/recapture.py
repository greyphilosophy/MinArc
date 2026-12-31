"""Rebuild both trace inputs directly from the pinned full Calgary inner image."""
from bench import *
import shutil,os
ROOT=P(__file__).resolve().parent
S=ROOT/"src"
import tempfile
BASE=ROOT
N=18022496
def patch(s,a,b):
    require(s.count(a)==1)
    return s.replace(a,b)
def header(*args):
    return (ROOT/'probe/expert.h').read_text().replace('k=1;k<INPUTS;k++','k=1;k<14;k++')
import hashlib,tempfile
def capture(cache,corpus):
    cache=cache.resolve()
    t=clock()
    raw=(ROOT/'probe/inner').read_bytes()
    require(sha(raw)=='694dacf95043a26ab4634baf91342e31cbeab450f12def9e311b972ce2880a2a')
    from decoder_source import probe
    source = probe()
    require(sha(source.encode())=='ecb3109540670b2eee7e8695176068227104cf01c70992a5e3446551c844a942')
    target=bytearray()
    for line in (ROOT/'calgary.sha256').read_text().splitlines():
        h,n=line.split()
        rawfile=(corpus/n).read_bytes()
        require(sha(rawfile)==h)
        target.extend(rawfile)
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        P('payload').write_bytes(raw[24744:])
        extra="""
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
        source=patch(source,'#include "expert.h"',extra+'\n#include "expert.h"')
        source=patch(source,'return Expert::forecast(f);','for(int i=0;i<16;i++)records[logged][i]=f[i];return Expert::forecast(f);')
        source=patch(source,'post.learn(y);pru();','records[logged][0]|=y;if(++logged==4096)flush_trace();post.learn(y);pru();')
        source=patch(source,'  for (Z i = 0; i < sizeof output;', '  flush_trace();\n  for (Z i = 0; i < sizeof output;')
        P('decoder.cpp').write_text(source)
        code=patch(header(16,2,8),'stretchOdds(ppm.forecast())','stretchOdds(levels[logged]=ppm.forecast())')
        P('expert.h').write_text(code)
        inc=S
        run('g++','-I',inc,*'-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 -fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib -ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables -fno-exceptions -fno-rtti -fno-pie -no-pie -c decoder.cpp -o decoder.o'.split())
        run('gcc','-c',inc/'packet.S','-o','packet.o')
        run('ld','--build-id=none','-T',inc/'image.ld','decoder.o','packet.o','-o','probe')
        build=elapsed(t)
        print('built',build,flush=True)
        with open('trace','wb') as log:
            out=sp.check_output(['./probe'],env={},stdin=sp.DEVNULL,stderr=log)
        require(out==target and P('trace').stat().st_size==34*N)
        with open('trace','rb') as log,open('signals','wb') as sig,open('levels','wb') as lvl:
            for start in range(0,N,4096):
                k=min(4096,N-start)
                sig.write(log.read(32*k))
                lvl.write(log.read(2*k))
        for name,digest in [('levels','38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a'),('signals','c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b')]:
            with open(name,'rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==digest)
            with open(name,'rb') as f,open(cache/name,'xb') as dst:shutil.copyfileobj(f,dst)
        os.chdir(BASE)
    (cache/'recapture.json').write_text(json.dumps(dict(output=sha(out),build=build,total=elapsed(t)),indent=2))
if __name__=='__main__':capture(P(sys.argv[1]),P(sys.argv[2]).resolve())
