"""Extra end-to-end diagnostic with cached teacher signals instead of live calls.

Run on a completed build directory, separately from the freestanding decoder.
The forecast pass derives the probability from the masked signals and checks
the main decisions. The output pass consumes the recorded probabilities,
compares every decoded bit and file ID, and decodes the other streams.
"""
import argparse
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
from ..stream.build import compile_reader
from ..stream.plan import change
from ..search import target,require,write,clock,elapsed,sha
from . import screen,lines

def check(out,cal,i):
    start=clock()
    ref,manifest=target(cal)
    r=screen.read(out/f'b{i}'/'row.json')
    src=out/f'l{i%32}'
    inner=(src/'inner').read_bytes()
    require(sha(inner)==r['inner'] and i in (164,192),'line model')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for n in ['signals','levels','arithmetic.h']:
            (d/n).symlink_to(out/n)
        main=inner[r['front']+42581:-23517]
        side=inner[-23517:-18275]
        require(sha(main)==r['stream'] and sha(side)==lines.SIDE,'data')
        (d/'main').write_bytes(main)
        (d/'side.bin').write_bytes(side)
        shutil.copyfile(src/'expert.h',d/'expert.h')
        code=change((screen.HERE/'bench.cpp').read_text(),'int pass=0;','int pass=1;')
        code=change(code,'m.learn(decoded);','''putchar(p&255); putchar(p>>8);
                    putchar(batch[j][6]>>8); putchar(decoded);
                    m.learn(decoded);''')
        code=code[:code.index('    printf(')]+'    return ferror(stdout);\n}\n'
        (d/'predict.cpp').write_text(code)
        sp.run(['g++',*screen.FLAGS,'-I.','predict.cpp','-o','predict'],cwd=d,check=True)
        with (d/'signals').open('rb') as f,(d/'forecast').open('wb') as sink:
            sp.run(['./predict','full','alt'],cwd=d,stdin=f,stdout=sink,check=True)
        n=4*screen.N
        require((d/'forecast').stat().st_size==n,'forecast size')
        src_text=(src/'decoder.cpp').read_text()
        src_text=change(src_text,'class Der{',r'''asm(".pushsection .rodata\n.global cached\ncached:\n.incbin \"forecast\"\n.popsection\n");
extern "C" const U8 cached[];
unsigned ci;
class Der{''')
        src_text=change(src_text,'U3 b=post.forecast(pr)*2+1',
          f'if(ci>={n})exit(16); U3 b=(cached[ci]+cached[ci+1]*256)*2+1')
        src_text=change(src_text,'post.learn(y);pru();',
          'if(cached[ci+2]!=fnu || cached[ci+3]!=y)exit(17);ci+=4;')
        loop='  for (Z i = 0; i < sizeof output;)'
        src_text=change(src_text,loop,f'if(ci!={n} || sp!=5242)exit(18);\n'+loop)
        compile_reader(d,inner[r['front']:],src_text,(src/'expert.h').read_text(),(src/'c').read_bytes())
        raw=sp.check_output(['./inner'],cwd=d,env={},stdin=sp.DEVNULL)
        require(raw==ref,'complete bytes')
        off=0
        for name,size,digest in manifest:
            require(sha(raw[off:off+size])==digest,name)
            off+=size
        require(len(raw)==off,'file lengths')
    receipt=dict(id=i,inner=r['inner'],files=len(manifest),output=sha(raw),
                 raw_bytes=len(raw),decisions=screen.N,cached=True,time=elapsed(start))
    write(out/f'cached-{i}.json',receipt)
    print(receipt,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('calgary',type=Path)
    args=parser.parse_args()
    for i in [164,192]:
        check(args.directory.resolve(),args.calgary,i)
