"""Offline diagnostic for neural runs. Omit the same implied bits as charge."""
import json
from pathlib import Path
import subprocess
import sys
from .bench import edit, s


def scores(work):
    src = (s.HERE/'charge.cpp').read_text()
    src = '#include <cmath>\n'+edit(src,'    Coder joint, restart;',
                                     '    double loss=0; Coder joint, restart;')
    src = edit(src,'joint.add(t.p,t.y);','''
        unsigned m=2*t.p+1;
        loss+=16-std::log2(double(t.y?m:65536-m));
        joint.add(t.p,t.y);''')
    src = edit(src,'    finish(true);','    printf("%.9f\\n",loss);')
    subprocess.run(['g++','-O3','-I',s.HERE,'-I',work/'control/decode','-x','c++',
                    '-','-o',work/'score'],input=src,text=True,check=True)
    out = {}
    for i in (0,11):
        name = s.FILES[i]
        out[name] = {}
        for k in ('control','network','joint'):
            d = work/k/name
            with (d/'encode.out').open('rb') as f:
                trace = f.read((5031488 if i==0 else 1974520)*4)
            value = subprocess.check_output([work/'score',str(i)],input=trace,cwd=d)
            out[name][k] = float(value)
    return out


if __name__=='__main__':
    print(json.dumps(scores(Path(sys.argv[1]).resolve()),indent=2))
