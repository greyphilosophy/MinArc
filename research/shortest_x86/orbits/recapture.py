"""Rebuild the pinned teacher cache and Calgary files from the PR 99 seed."""
from pathlib import Path
import subprocess
import sys
from ..derivative.search import BASE, shared as r, PIN
from ..suffix.screen import signals


def capture(w, seed):
    b = seed.read_bytes()
    r.check(r.sha256(b).hexdigest() == PIN)
    w.mkdir()
    inner=r.handoff(b);packet=inner[-561730:]
    r.reader_inputs(w)
    (w/'adaptive_expert.h').write_text(BASE)
    src=r.decoder(w,496323,False)
    r.check(r.image(w,src,packet)==inner)
    src=src.replace('struct ExpertView', '''static unsigned short records[4096][16];
static int used;
static void flushRecords(){
 const unsigned char *p=(const unsigned char*)records;
 long size=32*used;
 while(size>0){long n;asm volatile("syscall":"=a"(n):"a"(1L),"D"(2L),"S"(p),"d"(size):"rcx","r11","memory");
 if(n==-4)continue;
 if(n<=0)exit(6);
 size-=n;p+=n;}
 used=0;
}
struct ExpertView''').replace('return Expert::forecast(f);','for(int i=0;i<16;i++)records[used][i]=f[i];return Expert::forecast(f);').replace('post.learn(y);pru();','records[used++][0]+=y;if(used==4096)flushRecords();post.learn(y);pru();').replace('  for (Z i = 0; i < sizeof output;', 'flushRecords();for (Z i = 0; i < sizeof output;')
    (w/'probe').write_bytes(r.image(w,src,packet,extra_flags=['-O3','-ffp-contract=off']))

    probe = w/'probe'
    probe.chmod(0o700)
    with (w/'signals').open('wb') as f:
        raw = subprocess.check_output([probe], cwd=w, env={}, stdin=subprocess.DEVNULL, stderr=f)
    signals(w/'signals')
    cal = w/'cal'
    cal.mkdir()
    sizes = [111261,768771,610856,102400,377109,21504,246814,53161,82199,
             513216,39611,71646,49379,93695]
    manifest = (r.X.parent/'calgary.sha256').read_text().splitlines()
    for line, size in zip(manifest, sizes, strict=True):
        digest, name = line.split()
        data, raw = raw[:size], raw[size:]
        r.check(r.sha256(data).hexdigest() == digest)
        (cal/name).write_bytes(data)
    r.check(not raw)


if __name__ == '__main__':
    capture(*(Path(x).resolve() for x in sys.argv[1:]))
