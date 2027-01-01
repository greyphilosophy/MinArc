"""Generate the four-head research trace on x86-64 using the PR 99 teacher."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
from research.shortest_x86.sharing.factor import variants
from research.shortest_x86.sharing.run import reader_inputs, decoder, image

EXPECTED = 'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'


def build():
    packet = Path(__file__).with_name('teacher.bin').read_bytes()
    if hashlib.sha256(packet).hexdigest() != '01371dc09c487abb4d32286c9f92ee29c25dd7cd0df3c2a07a73059454956486':
        raise ValueError('wrong teacher stream')
    with tempfile.TemporaryDirectory(dir='.') as work:
        w = Path(work).resolve()
        reader_inputs(w)
        (w/'adaptive_expert.h').write_text(next(variants())[1])
        src = decoder(w, 496323, False)
        src = src.replace('#include "adaptive_expert.h"', '#include "adaptive_expert.h"\n' + LOG)
        src = src.replace('return Expert::forecast(f);',
                          'for(int i=0;i<16;i++)records[used][i]=f[i];return Expert::forecast(f);')
        src = src.replace('post.learn(y);pru();',
                          'records[used++][0]+=y;if(used==4096)flushRecords();post.learn(y);pru();')
        # GEO and PIC have no teacher records. Neither stream is in the fixture.
        src = src[:src.index('if(fnu==12){')] + 'if(fnu==12)break;\n' + src[src.index('U3 of=row[0]'):]
        src = src[:src.index('  for (Z i = 0; i < sizeof output;')] + 'flushRecords();exit(0);}\n'
        image(w, src, bytes(42581) + packet + bytes(4), extra_flags=('-O3',))
        trace = w/'signals'
        with trace.open('xb') as log:
            subprocess.run([w/'image'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=log, check=True, env={}, timeout=2400)
        with trace.open('rb') as f:
            if trace.stat().st_size != 576719872 or hashlib.file_digest(f, 'sha256').hexdigest() != EXPECTED:
                raise ValueError('incorrect teacher replay')
        Path('SIGNALS').hardlink_to(trace)


LOG = r'''
static unsigned short records[4096][16];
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
'''

if __name__ == '__main__':
    build()
