"""Terminal reachability for the file-conditioned, calibrated Calgary winner."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
from unified_payload import exclude, SIDE
from frontier import r, HERE

TRACE='9f0c55d2a5fb9828b9fa059bda8a7c65639c724008316888ef112a37913f39b8'
CALIBRATED='f5f56b8c07c13450cedd4eb1f30a39cbff49f2a4bdf62030d1964cc3139346d1'
ELF='6d4ca8e24ff99de44e0da165a4c12fc08e08614d41402b0ce8d785b3f947f421'
MAIN='e98e38cc9eace8c36321f3c3c952eac038cd27b2ceff45f8a7a607731aaf0ac9'
KEY=[1,0,4096,8,2,0]

# Independent of the generated Expert header. Apply only the chosen transform.
ADAPT=r'''
#include <cstdio>
#include <cstdint>
int main(){
    uint16_t word;
    for(unsigned i=0;i<18022496;i++){
        if(fread(&word,2,1,stdin)!=1 || word>=8192)return 1;
        unsigned p=word>>1, low=p<2048?p:4095-p;
        if(low<8)low+=low/4;
        unsigned q=p<2048?low:4095-low;
        word=2*q+(word&1);
        if(fwrite(&word,2,1,stdout)!=1)return 2;
    }
    return getchar()!=EOF || ferror(stdin) || fflush(stdout);
}
'''


def certify(main,side,stats):
    total,lo,hi,x=stats
    if stats!=(3977244,1898129622,3606000423,2147491342):
        raise ValueError('unexpected arithmetic interval')
    extra=total-8*len(main)
    if extra!=28 or main[-4:]!=bytes.fromhex('8567a480') or side[:4]!=bytes.fromhex('0001e0ea'):
        raise ValueError('unrecognized boundary')
    last=int.from_bytes(main[-1:]+side[:4],'big')>>4
    # E3 leaves the final register displaced by 2^31 from the input's
    # low word. The interval straddles two adjacent 32-bit blocks.
    word=last&0xffffffff
    if word!=7694 or word+(1<<31)!=x or not 0<=lo<=x<=hi<2**32:
        raise ValueError('unexpected code-word bias')
    if not word+lo-x<0<=word+hi-x<2**32:
        raise ValueError('unexpected block count')
    # The final high nibble is 8, so subtracting one from the high
    # prefix changes only that nibble. Both alternatives must be rejected.
    ruled=exclude(main,side,total-32)
    preceding=exclude(main[:-1]+bytes([main[-1]-16]),side,total-32)
    valid=[b for b in range(256) if lo<=x+(b-main[-1])*(1<<extra)<=hi]
    if valid!=list(range(128,134)):
        raise ValueError('unexpected final bytes')
    return dict(minimum=len(main),consumed_bits=total,forced_bits=total-36,block_prefix_bits=total-32,
                block_offsets=[-1,0],previous_excluded=preceding,
                fixed_side_bits=extra,interval=[lo,hi],register=x,excluded=ruled,
                valid_last_bytes=valid,original_last=main[-1])


def demo(workdir:Path,trace:Path,elf:Path):
    start=r.clock()
    w=Path(workdir).resolve()/'discovery-range'
    w.mkdir(exist_ok=True,parents=True)
    trace=Path(trace).resolve()
    raw=Path(elf).read_bytes()
    main=raw[-497152-23977:-23977]
    side=raw[-23977:-18275]
    for data,digest in [(raw,ELF),(trace.read_bytes(),TRACE),(main,MAIN),(side,SIDE)]:
        if sha256(data).hexdigest()!=digest:raise ValueError('unexpected winner or trace')
    t=r.clock()
    flags=['g++','-O3','-std=c++17']
    subprocess.run([*flags,'-x','c++','-','-o','adapt'],input=ADAPT,text=True,cwd=w,check=True)
    subprocess.run([*flags,HERE/'unified_payload.cpp','-o','range'],cwd=w,check=True)
    build=r.elapsed(t)
    t=r.clock()
    with trace.open('rb') as f,(w/'values').open('wb') as out:
        subprocess.run(['./adapt'],stdin=f,stdout=out,cwd=w,check=True)
    if sha256((w/'values').read_bytes()).hexdigest()!=CALIBRATED:
        raise ValueError('forecast drift')
    adapt=r.elapsed(t)

    def replay(candidate):
        t=r.clock()
        (w/'with_side').write_bytes(candidate+side)
        stats=subprocess.check_output(['./range','with_side','values'],cwd=w,text=True)
        if (w/'reencoded').read_bytes()!=main:raise ValueError('packet mismatch')
        return tuple(map(int,stats.split())),r.elapsed(t)

    stats,control=replay(main)
    info=certify(main,side,stats)
    b=info['valid_last_bytes'][-1]
    stats2,alternate=replay(main[:-1]+bytes([b]))
    if stats2!=(*stats[:3],stats[3]+(b-main[-1])*(1<<28)):
        raise ValueError('terminal displacement')
    t=r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true',HERE/'DiscoveryRange.lean'],cwd=w,check=True)
    proof=r.elapsed(t)
    return dict(elf=ELF,trace=TRACE,calibrated=CALIBRATED,key=KEY,
                main=MAIN,side=SIDE,decisions=18022496,replayed_last=b,**info,
                build=build,adapt=adapt,control=control,alternate=alternate,
                proof=proof,timing=r.elapsed(start))


if __name__=='__main__':
    import sys
    print(json.dumps(demo(*map(Path,sys.argv[1:])),indent=2))
