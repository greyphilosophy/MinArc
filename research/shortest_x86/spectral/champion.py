"""Train the shared Long20 reader on the final coding residual."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from .bench import HERE, edit, s
from .logloss import expert
from ..head_search.compact import edit as long20
from ..shared_prediction.model import variant
from ..match_champion.bench import price, r

N = 18022496


def check(test):
    if not test:
        raise ValueError('champion feedback mismatch')


def train(w, cache):
    for name, digest in json.loads((HERE/'champion_inputs.json').read_text()).items():
        check(r.sha256((cache/name).read_bytes()).hexdigest()==digest)
    w.mkdir(mode=0o700)
    for name in ['composition.h','fork.h','image.ld','learned.inc','side']:
        shutil.copyfile(cache/name,w/name)
    src, trie = variant(43)
    (w/'backoff.h').write_text(trie)
    (w/'adaptive_expert.h').write_text(expert(src))
    reader = 'static float codingP;\n'+long20((cache/'reader').read_text(),1)
    reader = edit(reader,'int e=((y<<12)-pr[i])*7;',
                  'int e=((y<<12)-(3*pr[i]+int(codingP*4096))/4)*7;')
    reader = edit(reader,'post.learn(y);pru();','codingP=b/65536.f;post.learn(y);pru();')
    (w/'reader').write_text(reader)
    # Bypass only arithmetic decoding. Preserve the context mixer, post
    # and Long20 updates, byte transformations and inter-file state.
    code = r.decoder(w,492914,True)
    code = edit(code,'class Der{',s.WRITE+'unsigned ti, forecasts[18022496];\nclass Der{')
    code = edit(code,'packet+535495','packet')
    code = edit(code,'cursor=42581;', 'cursor=4573;')
    code = code[:code.index('y=0;\nif(predicted')]+'''
y=packet[4573+ti];
forecasts[ti++]=(b>>1)|(fnu<<16)|(y<<24);
'''+code[code.index('if(predicted<0)e+='):code.index('while(1){\nb=1<<31;')]+code[code.index('c=c*2+y;'):]
    code = edit(code,'if(fnu==12){','''if(fnu==12){
            if(ti!=18022496)exit(22);
            send(forecasts,sizeof forecasts);exit(0);''')
    labels = (cache/'forecast').read_bytes()
    payload = (w/'side').read_bytes()+labels[3::4]
    encoder = r.image(w,code,payload,extra_flags=s.FLAGS)
    data, seconds = s.run(w,encoder,'encoder')
    check(len(data)==4*N and data[2::4]==labels[2::4] and data[3::4]==labels[3::4])
    print('forecast verified',seconds,flush=True)
    return seconds


def encode(w,cache):
    subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    with (w/'encoder.out').open('rb') as f:
        groups = json.loads(subprocess.check_output([w/'trace','0','8'],cwd=w,stdin=f))
    tail = (cache/'packet').read_bytes()
    packet = tail[:42267]+bytes(493002)+tail[-22826:]
    elf, row = price(w,packet,expert(variant(43)[0]))
    (w/'feedback.run').write_bytes(elf)
    row.update(groups=groups)
    print(row,flush=True)
    (w/'price.json').write_text(json.dumps(row,indent=2)+'\n')
    return row


def verify(path,cal):
    files = s.corpus(cal)
    expected = b''.join(files[n] for n in sorted(files))
    blob = path.read_bytes()
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'archive'
        exe.write_bytes(blob)
        exe.chmod(0o700)
        out = subprocess.run([exe],cwd=tmp,env={},stdin=subprocess.DEVNULL,
                             capture_output=True,check=True)
    check(not out.stderr and out.stdout==expected and len(expected)==3141622)
    return dict(output=r.sha256(expected).hexdigest(),sha=r.sha256(blob).hexdigest(),
                total=len(blob),seconds=round(time.monotonic()-start,3))


def prepare(cache, shared, seed):
    """Convert the existing shared_prediction benchmark outputs to pinned inputs."""
    cache.mkdir(mode=0o700)
    blob = seed.read_bytes()
    check(r.sha256(blob).hexdigest()=='d51ceefb3b4ea1df645868a3973680e8ab2d62db7570dddde4b2aabaa9fb75fb')
    (cache/'packet').write_bytes(r.handoff(blob)[-558116:])
    names = {'reader':'original','main':'long20','elf.run':'winner.run'}
    for name in json.loads((HERE/'champion_inputs.json').read_text()):
        if name != 'packet':
            shutil.copyfile(shared/names.get(name,name),cache/name)


def diagnose(w,cache):
    # Both measurements run the very same arithmetic coder with implied
    # decisions excluded. The control must reproduce the pinned stream.
    d = w/'loss'
    d.mkdir()
    for name in ['fork.h','side']:
        shutil.copyfile(cache/name,d/name)
    for name,path in [('filter','head_search/long20.cpp'),('trace','precision/trace.cpp')]:
        subprocess.run(['g++','-O3','-DFILE_LOSS','-I',d,r.X/path,'-o',d/name],check=True)
    with (cache/'forecast').open('rb') as f, (d/'baseline').open('wb') as out:
        subprocess.run([d/'filter'],stdin=f,stdout=out,check=True)
    result = {}
    for label,path,stream in [('control',d/'baseline',cache/'main'),
                              ('feedback',w/'encoder.out',w/'main')]:
        with path.open('rb') as f:
            rec = subprocess.run([d/'trace','0','8'],cwd=d,stdin=f,capture_output=True,check=True)
        check((d/'main').read_bytes()==stream.read_bytes())
        loss = list(map(float,rec.stderr.split()))
        check(len(loss)==12)
        result[label] = dict(zip(s.FILES[:12],loss))
    return result


def report(w,cache):
    control = min(json.loads((r.X/'shared_prediction/grid.json').read_text()),key=lambda x:x['total'])
    feedback = json.loads((w/'price.json').read_text())
    data = dict(ideal_bytes=diagnose(w,cache),forecast_seconds=float((w/'time').read_text()))
    for name,row in [('control',control),('feedback',feedback)]:
        run = json.loads((w/(name+'.json')).read_text())
        check(row['sha']==run['sha'] and row['total']==run['total'])
        data[name] = dict(run,main=row['main'],packed=row['packed'],fixed=61369)
    (w/'champion.json').write_text(json.dumps(data,indent=2)+'\n')
    (w/'ChampionPrices.lean').write_text(certify(data))


def certify(data):
    from math import isfinite
    prior = min(json.loads((r.X/'shared_prediction/grid.json').read_text()),key=lambda x:x['total'])
    check(prior['index']==43 and prior['mode']=='long20')
    check(all(data['control'][k]==prior[k] for k in ('sha','main','packed','total')))
    lines = ['import Std','','namespace MinArc.ChampionPrices','',
             'def fixed := 37467 + 4573 + 18249 + 1080',
             'theorem fixed_price : fixed = 61369 := by decide','']
    for name in ['control','feedback']:
        row = data[name]
        check(row['output']=='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        check(len(bytes.fromhex(row['sha']))==32 and row['seconds']>0)
        check(all(type(row[k]) is int and row[k]>0 for k in ('main','packed','fixed','total')))
        check(row['fixed']==61369 and row['main']+row['packed']+61369==row['total'])
        losses = data['ideal_bytes'][name]
        check(set(losses)==set(s.FILES[:12]) and all(isfinite(x) and x>0 for x in losses.values()))
        lines += [f'def {name} := {row["main"]} + {row["packed"]} + fixed',
                  f'theorem {name}_price : {name} = {row["total"]} := by decide','']
    best = min(('control','feedback'),key=lambda key:data[key]['total'])
    lines += [f'theorem minimum : min control feedback = {best} ∧',
              f'    {best} = {data[best]["total"]} := by decide','','end MinArc.ChampionPrices','']
    age = r.X/'age_retention'
    witness = json.loads((age/'native.json').read_text())
    row = min(json.loads((age/'layouts.json').read_text()),key=lambda x:x['total'])
    check(witness['sha']==row['sha'] and witness['exact'] and witness['native'])
    check(witness['output']==data['control']['output'] and witness['status']==0)
    check((row['main'],row['packed'],row['total'])==(492908,14802,569079))
    lines[-2:] = ['def ageRetention := 492908 + 14802 + fixed',
                  'theorem witnessedMinimum : min ageRetention (min control feedback) = ageRetention ∧',
                  '    ageRetention = 569079 := by decide','','end MinArc.ChampionPrices','']
    return '\n'.join(lines)


def run(shared,seed,cal,w):
    w.mkdir(mode=0o700)
    cache = w/'inputs'
    prepare(cache,shared,seed)
    work = w/'model'
    seconds = train(work,cache)
    (work/'time').write_text(str(seconds))
    encode(work,cache)
    for name,path in [('control',cache/'elf.run'),('feedback',work/'feedback.run')]:
        (work/(name+'.json')).write_text(json.dumps(verify(path,cal)))
    report(work,cache)


if __name__=='__main__':
    if len(sys.argv)==1:
        check(certify(json.loads((HERE/'champion.json').read_text()))==
              (HERE/'ChampionPrices.lean').read_text())
    else:
        run(*(Path(arg).resolve() for arg in sys.argv[1:]))
