"""Trace the measured failure-history ELF via a hosted copy of its predictor."""
from pathlib import Path
import json, hashlib, subprocess, sys, tempfile
root=Path(__file__).resolve().parents[2]
core=root/'core'
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def run(image, originals, alternative=None):
    report=json.loads((root/'evidence/causal-sfx.json').read_text())
    if alternative:
        alt=json.loads(alternative.read_text())
        report['output_sha256']=alt['sha256']
        report['coding_order']=alt['order']
        assert alt['recovered']==report['input_sha256']
        assert alt['program_bytes']==332
        size=alt['payload']
    else:
        size=616052
    elf=image.read_bytes()
    assert hashlib.sha256(elf).hexdigest()==report['output_sha256']
    files={}
    for line in (root/'research/calgary.sha256').read_text().splitlines():
        digest,name=line.split()
        files[name]=(originals/name).read_bytes()
        assert hashlib.sha256(files[name]).hexdigest()==digest
    with tempfile.TemporaryDirectory() as td:
        w=Path(td)
        (w/'payload').write_bytes(elf[-size-332:-332])
        (w/'program').write_bytes(elf[-332:])
        (w/'tile').write_bytes(b'')
        main=(core/'outcome/main.cpp').read_text()
        main=one(main,'#include "../sfx/causal.h"','#include "causal.h"')
        main=one(main,'if(reader.width && !k && pos%reader.width==0)reader.start(ac);',
          '''if(reader.width && !k && pos%reader.width==0){
              int prior=reader.choice;
              reader.start(ac);
              tags+=prior==4?2:prior==reader.choice?1:3;
              blocks++;
          }''')
        main=one(main,'if(k==7&&memory)memory->radix.update(pre&255);',
            '''if(k==7&&memory)memory->radix.update(pre&255);
            if(k==7 && pos+1==boundary){
                fprintf(stderr,"%u %u %u %u %.6f\\n",pos+1,ac.b.pos-32,tags,blocks,double(clock())/CLOCKS_PER_SEC);
                boundary+=lengths[++idx];
            }''')
        (w/'model.inc').write_text(main)
        s=(core/'sfx/switch.cpp').read_text()
        s=one(s,'#include "../outcome/main.cpp"','#include "model.inc"')
        s=one(s,'extern "C" __attribute__((noreturn,force_align_arg_pointer)) void start(){','int main(){')
        s=s.split('// Freestanding GCC')[0]
        s=one(s,'reader.finish(ac);','reader.finish(ac);fprintf(stderr,"end %u %u\\n",ac.b.pos,ac.b.bytes*8);')
        lens=','.join(str(len(files[n])) for n in report['coding_order'])
        s='#include <cstdio>\n#include <ctime>\nstatic unsigned tags,blocks,idx,lengths[]={'+lens+',0},boundary=lengths[0];\n'+s
        (w/'trace.cpp').write_text(s)
        subprocess.run(['g++','-O3','-std=c++17','-DMINARC_SWITCH_ELF','-DLEVEL=3','-DCAUSAL=1','-DRESULT_LENGTH=3141622','-DLENGTH=3141622','-DPLAN_SIZE=332','-ffp-contract=off','-I',core/'outcome','-I',core/'sfx','trace.cpp',core/'sfx/packet.S','-o','trace'],cwd=w,check=True)
        x=subprocess.check_output([w/'trace'],cwd=w)
        if x != b''.join(files.values()): raise ValueError('trace reconstruction failed')
        print('verified',hashlib.sha256(x).hexdigest())
if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
