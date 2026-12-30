"""Discover bank partitions and feature representations from pinned causal teacher signals."""
import json, subprocess, hashlib
from concurrent.futures import ThreadPoolExecutor
from frontier import HERE,r

N=18022496
SAMPLE=1048576
CACHE={'signals':'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b',
       'levels':'38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a',
       'decoder.cpp':'ecb3109540670b2eee7e8695176068227104cf01c70992a5e3446551c844a942',
       'inner':'694dacf95043a26ab4634baf91342e31cbeab450f12def9e311b972ce2880a2a'}
LAWS=['lg','lg+16*guess','lg+16*(fails&1)','lg+16*(file>=10)']
REPS=['base','base*0.5f','(guess?1.f:-1.f)']
DEFS='INPUTS=16 LAYERS=18 RATE=13 BANKS=7 PPM_DEPTH=12 PPM_ESCAPE=1 PPM_UPDATE=1 CACHED_PPM'.split()


def validate(cache):
    for name,digest in CACHE.items():
        with (cache/name).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError(name)


def header(law,rep):
    s=(HERE/'expert.h').read_text()
    s=s.replace('confidence=(guess?4095-p:p)>>6',
        'q=(guess?4095-p:p)+1, lg=31-__builtin_clz(q), confidence='+LAWS[law])
    s=s.replace('k=1;k<INPUTS;k++','k=1;k<14;k++')
    return s.replace('features[0]=base;',f'features[0]={REPS[rep]};')


def setup(w,cache):
    w.mkdir(exist_ok=True)
    (w/'side.bin').write_bytes((cache/'inner').read_bytes()[-23977:-18275])
    if not (w/'levels').exists():(w/'levels').symlink_to((cache/'levels').resolve())
    if (w/'levels').resolve()!=(cache/'levels').resolve():raise ValueError('levels')


def train(w,cache,key,n):
    setup(w,cache)
    (w/'expert.h').write_text(header(*key) if key is not None else (HERE/'expert.h').read_text().replace('k=1;k<INPUTS;k++','k=1;k<14;k++'))
    src=(HERE/'experts.cpp').read_text().replace('constexpr int n=18022496;',f'constexpr int n={n};')
    if n<N:src=src.replace(' || getc(f)!=EOF','').replace('if(getchar()!=EOF)return 4;','')
    src=src.replace('ac.finish("trial.bin");','''ac.finish("trial.bin");
    f=fopen("forecast","wb");
    if(!f || fwrite(expected,2,n,f)!=n || fclose(f))return 11;''')
    (w/'host.cpp').write_text(src)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',HERE,*['-D'+d for d in DEFS],
                    'host.cpp','-o','host'],cwd=w,check=True)
    with (cache/'signals').open('rb') as f:subprocess.run(['./host'],cwd=w,stdin=f,check=True)
    data=(w/'trial.bin').read_bytes()
    return dict(key=key,n=n,main=len(data),sha=r.digest(data),trace=r.digest((w/'forecast').read_bytes()))


def screen(w,cache):
    w.mkdir(exist_ok=True)
    start=r.clock()
    validate(cache)
    keys=[[i,j] for i in range(len(LAWS)) for j in range(len(REPS))]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(lambda k:train(w/f's{k[0]}{k[1]}',cache,k,SAMPLE),keys))
    winner=min(rows[1:],key=lambda row:row['main'])
    s=dict(rows=rows,winner=winner['key'],timing=r.elapsed(start))
    (w/'screen.json').write_text(json.dumps(s))
    print([(x['key'],x['main']) for x in rows],flush=True)
    start=r.clock()
    with ThreadPoolExecutor(max_workers=2) as pool:
        complete=list(pool.map(lambda k:train(w/f'f{k[0]}{k[1]}',cache,k,N),[[0,0],s['winner']]))
    if complete[0]['sha']!='e114424080a2090357207b7b5bf3f4200f456f70efd14d324e10ace0df667f85':
        raise ValueError('log control did not reproduce')
    out=dict(rows=complete,timing=r.elapsed(start))
    (w/'full.json').write_text(json.dumps(out))
    print(out)
