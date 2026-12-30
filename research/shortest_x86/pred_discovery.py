"""Discover a small post-forecast predictor by exact log-loss histograms."""
from pathlib import Path
import json
import subprocess
from frontier import r,HERE
from unified_payload import TRACE,MAIN,SIDE


def header(key,base=None):
    mode,a,b,cut,shift,bias=key
    code=((HERE/'expert.h').read_text() if base is None else base).replace('k<INPUTS;k++','k<14;k++')
    if any(code.count(token)!=1 for token in ['return v>4095?4095:v;','    U fails=','void learn(U y){']):
        raise ValueError('incompatible expert header')
    if not mode:return code
    state=('(31-__builtin_clz(f[7]))' if mode==2 else
           '(previous&2047)' if mode==3 else 'previous')
    cond=[]
    if a:cond.append(f'{state}>={a}')
    if (b<(8 if mode==2 else 2048 if mode==3 else 4096)):
        cond.append(f'{state}<{b}')
    if cut<2048:cond.append(f'low<{cut}')
    update=''
    if mode>=3:
        code=code.replace('    U fails=', '    U previous=0;\n    U fails=')
        if mode==4:
            update='previous=low+((v>>11)<<11);'
            code=code.replace('void learn(U y){','void learn(U y){\n        previous^=y<<11;')
        else:update='previous=low;'
    return code.replace('return v>4095?4095:v;',f'''v=v>4095?4095:v;
        U mask=-(v>>11)&4095,low=v^mask;
        bool active={' && '.join(cond) or 'true'};
        {update}
        if(active)low+={bias}+(low>>{shift});
        return low^mask;''')


def demo(w,trace,side,*,expected_trace=TRACE,expected_main=MAIN,base=None):
    start=r.clock()
    w=Path(w).resolve()
    trace=Path(trace).resolve()
    if r.digest(trace.read_bytes())!=expected_trace or r.digest(Path(side).read_bytes())!=SIDE:
        raise ValueError('trace or side mismatch')
    w.mkdir(exist_ok=True,parents=True)
    for i in range(5):(w/str(i)).mkdir(exist_ok=True)
    (w/'side.bin').write_bytes(Path(side).read_bytes())
    t=r.clock()
    subprocess.run(['g++','-std=c++17','-O3',HERE/'pred_discovery.cpp','-o','discover'],cwd=w,check=True)
    build=r.elapsed(t)
    t=r.clock()
    with trace.open('rb') as f:
        out=subprocess.check_output(['./discover'],cwd=w,stdin=f,text=True)
    encode=r.elapsed(t)
    rows=[]
    for i,line in enumerate(out.splitlines()):
        vals=line.split()
        key=list(map(int,vals[:6]))
        if key[0]!=i:raise ValueError('wrong mode')
        folder=w/str(i)
        data=(folder/'trial.bin').read_bytes()
        if not i and r.digest(data)!=expected_main:raise ValueError('control')
        (folder/'expert.h').write_text(header(key,base))
        rows.append(dict(key=key,screened=int(vals[6]),saved_bits=float(vals[7]),
                         main=len(data),stream=r.digest(data)))
    if len(rows)!=5:raise ValueError('missing model')
    a=dict(trace=expected_trace,main=expected_main,decisions=18022496,rows=rows,build=build,encode_verify=encode,timing=r.elapsed(start))
    (w/'discovery.json').write_text(json.dumps(a,indent=2)+'\n')
    return a


if __name__=='__main__':
    import sys
    print(demo(*sys.argv[1:]))
