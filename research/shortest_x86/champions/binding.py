"""Regression test for nested include resolution on all full record plans."""
import json
import subprocess
from pathlib import Path
import sys
from . import anneal, project
from .bank import r, ANCHOR


def exercise(w,geo,folders):
    t=r.clock()
    w.mkdir()
    r.reader_inputs(w)
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    (w/'test.cpp').write_text('#include <cstdio>\n'+flags+"""
#include "composition.h"
int main(){
    unsigned char data[102400]={},stream[120000]={};
    if(!fread(stream,1,sizeof stream,stdin))return 1;
    geo::run(data,stream);
    fwrite(data,1,sizeof data,stdout);
}
""")
    expected=geo.read_bytes()
    trials=[]
    for folder,name in zip(folders,('annealed','compact'),strict=True):
        grid=json.loads((folder/(name+'.json')).read_text())
        for i,row in enumerate(grid['rows']):
            spans=grid['trials'][i][1]
            project.bind(w,spans)
            elf=(folder/f'{i}.run').read_bytes()
            r.check(r.sha256(elf).hexdigest()==row['sha'])
            payload=r.handoff(elf)[-(row['geo']+496323+22826):]
            subprocess.run(['g++','-I',r.X/'precision','-I',r.X,'-I',r.X/'dequant/stream/src',
                            '-Oz','-fwrapv','-fno-strict-aliasing','-ffp-contract=off',
                            '-MD','-MF','headers','test.cpp','-o','test'],cwd=w,check=True)
            deps=(w/'headers').read_text()
            r.check('learned.inc' in deps and 'dequant/stream/src/learned.inc' not in deps)
            result=subprocess.check_output([w/'test'],input=payload[:row['geo']])
            r.check(result==expected)
            trials.append(dict(name=name,index=i,sha=r.sha256(result).hexdigest(),
                               schedule=r.sha256((w/'learned.inc').read_bytes()).hexdigest()))
            print(name,i,flush=True)
    (w/'binding.json').write_text(json.dumps(dict(rows=trials,cost=r.elapsed(t)),indent=2)+'\n')


if __name__=='__main__':
    exercise(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),list(map(Path,sys.argv[3:])))
