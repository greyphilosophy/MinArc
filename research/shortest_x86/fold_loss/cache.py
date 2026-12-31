"""Keep four upstream inputs fixed, never the adaptive mixer state."""
from pathlib import Path
import hashlib
import subprocess
import json
from ..suffix import screen
from ..final_loss.run import PINS,generate,r,once

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def capture(w,signals):
    t=r.clock()
    w.mkdir()
    screen.signals(signals)
    src,trie=generate('cross')
    src=once(src,'consult(prefix,file);','consult(prefix,file);if(fwrite(features+16,16,1,cache)!=1)abort();')
    src='static FILE *cache=fopen("features","wb");\n'+src
    screen.compile_model(w,'cross',lambda _:(src,trie))
    with (w/'forecast').open('wb') as f:
        subprocess.run([w/'probe',signals,str(r.N)],cwd=w,stdout=f,check=True)
    r.check(digest(w/'forecast')==PINS['cross'])
    r.check((w/'features').stat().st_size==16*r.N)
    rec=dict(features=digest(w/'features'),cost=r.elapsed(t))
    (w/'capture.json').write_text(json.dumps(rec))
    return rec


def render(src):
    # The values produced by PPM, state and word heads are upstream of
    # the mixer. Remove those heads only in this private trace executable.
    a=src.index('#define WIDTH')
    b=src.index('    U forecast(const H *f){')
    src=src[:a]+src[b:]
    a=src.index('#if PPM_DEPTH',src.index('    U forecast(const H *f){'))
    b=src.index('float z=0;',src.index('consult(prefix,file);',a))
    src=src[:a]+'if(fread(features+16,16,1,cache)!=1)abort();'+src[b:]
    return once(src,'observe(y);ppm.learn(y);','')


def compile_cached(w,src):
    probe=(screen.HERE/'probe.cpp').read_text()
    probe=once(probe,'#include "adaptive_expert.h"',
               'static FILE *cache;\n#include "cached.h"')
    probe=once(probe,'assert(argc==3);','assert(argc==4);cache=fopen(argv[3],"rb");assert(cache);')
    (w/'cached.h').write_text(render(src))
    (w/'cached.cpp').write_text(probe)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,w/'cached.cpp','-o',w/'cached'],check=True)
