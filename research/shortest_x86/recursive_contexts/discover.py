from bench import *
import os,re,shutil,multiprocessing as mp,itertools
ROOT=P(__file__).resolve().parent
S=ROOT/'src'
C=ROOT/'cache'
OUT=ROOT/'runs'
OUT.mkdir(exist_ok=True)
def original():
    t=(S/'expert.h').read_text().split('U idx[]={')[1].split('};')[0]
    return [a.strip() for a in re.sub(r'#.*','',t).split(',') if a.strip()]
def emit(plan):
    cols=original()
    require(len(cols)==18)
    for i,x in plan:
        cols[i]=x
    active=[x for x in cols if x]
    h=(S/'expert.h').read_text()
    return re.sub(r'U idx\[\]=\{.*?\};','U idx[]={'+','.join(active)+'};',h,flags=re.S),len(active)
def encode(task):
    name,plan=task
    d=OUT/name
    d.mkdir(exist_ok=True)
    os.chdir(d)
    start=clock()
    h,n=program(plan)
    P('expert.h').write_text(h)
    shutil.copy(S/'experts.cpp','host.cpp')
    P('side.bin').write_bytes((C/'inner').read_bytes()[-23977:-18275])
    if not P('levels').exists():P('levels').symlink_to(C/'levels')
    defs='INPUTS=16 LAYERS=%s RATE=13 BANKS=7 PPM_DEPTH=12 PPM_ESCAPE=1 PPM_UPDATE=1 CACHED_PPM'%n
    run('g++','-O3','-ffp-contract=off','-I',S,*['-D'+x for x in defs.split()],'host.cpp','-o','host')
    with (C/'signals').open('rb') as f:sp.run(['./host'],stdin=f,check=True)
    buf=P('trial.bin').read_bytes()
    if name=='base':require(buf==(C/'inner').read_bytes()[-23977-497152:-23977])
    r=dict(name=name,plan=plan,layers=n,main=len(buf),sha=sha(buf),time=elapsed(start))
    print(name,len(buf),flush=True)
    P('encode.json').write_text(json.dumps(r))
    return r
def batch(fn,tasks,workers=5):
    with mp.get_context('fork').Pool(workers) as p:return p.map(fn,tasks,chunksize=1)
def first():
    return [('base',[])]+[('drop%02d'%i,[(i,'')]) for i in range(18)]
if __name__=='__main__':
    t=clock()
    batch(encode,first())
    (ROOT/'phase1.json').write_text(json.dumps(elapsed(t)))

def program(plan):
    distance,bits,rule=plan
    require(1<=bits<=8 and bits<=distance and distance+9-bits<=32)
    idx=f'15872+(((hist>>{distance})&{(1<<(9-bits))-1})<<{bits})+(hist&{(1<<bits)-1})'
    h,n=emit([(2,''),(13,''),(10,idx)])
    steps=['1.f','0.75f','0.875f','1.125f','1.25f','(guess==y?0.75f:1.f)','(guess==y?1.f:0.75f)']
    return h.replace('*(1.f/(1<<RATE))','*('+steps[rule]+'/(1<<RATE))'),n
