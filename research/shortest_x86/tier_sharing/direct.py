"""Deterministic final probability corrections on the PR 201 recall expert."""
import hashlib
import json
from pathlib import Path
import resource
import shutil
import subprocess

from ..five_experts.model import generate as incumbent
from ..suffix.screen import compile_model, signals
from ..tempering import audit as tuning
from ..tempering.build import bank, link, r, setup
from ..tempering.global_fit import configure
from ..width_tiers import repack
from ..word_retention.models import once
from .full import CONTROL, MODES, recover

HERE = Path(__file__).resolve().parent
PIN = 'd88f3e6c0ac3211c453cd3a01aa478633c4561eb32c98383361e15c44cad8f30'
MENU = ('incumbent', *MODES)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def generate(mode):
    src, trie = incumbent('recall')
    if mode == 'incumbent':
        return src, trie
    shared = MODES.index(mode)
    # Leave finalP, PPM, retrieval and every upstream training update alone.
    src = once(src, 'return v>32767?32767:v;',
               'return tierdirect::predict(v>32767?32767:v,file);')
    src = once(src, 'void learn(U y){',
               'void learn(U y){tierdirect::observe(y,fnu);')
    return f'#define DIRECT_SHARED {shared}\n' + (HERE/'direct.h').read_text() + src, trie


def base_forecast(w, path):
    t = r.clock()
    signals(path)
    compile_model(w, 'incumbent', generate)
    with (w/'forecast').open('wb') as f:
        subprocess.run([w/'probe', path, str(r.N)], stdout=f, check=True)
    r.check(digest(w/'forecast') == PIN)
    return r.elapsed(t)


def correct(w, source, mode):
    subprocess.run(['g++','-std=c++17','-O3',f'-DDIRECT_SHARED={MODES.index(mode)}',
                    HERE/'direct.cpp','-o',w/'correct'],check=True)
    with source.open('rb') as f, (w/'forecast').open('wb') as g:
        run = subprocess.run([w/'correct'], stdin=f, stdout=g, stderr=subprocess.PIPE, check=True)
    counts = list(map(int,run.stderr.split()))
    r.check(counts[:4] == [22264,211127,96030,49784] and len(counts)==8)
    return dict(types=counts[0], repeats=counts[1:4], votes=counts[4:7], changed=counts[7])


def offer(root, seed, corpus, source, mode):
    t = r.clock()
    w = root/mode
    w.mkdir()
    r.check(digest(source)==PIN)
    stats = {}
    if mode == 'incumbent':
        forecast = source
    else:
        stats = correct(w,source,mode)
        forecast = w/'forecast'
    return pack_forecast(root,seed,corpus,mode,forecast,generate,stats,t)


def pack_forecast(root,seed,corpus,mode,forecast,render,stats,t,*,reader_edit=None):
    """Arithmetic-code a complete forecast and price all four real reader layouts."""
    w = root/mode
    r.check(forecast.stat().st_size == 4*r.N)
    packet = setup(w,seed,corpus)
    header = configure(w,tuning.read('descent')['winner'],tuning.read('pool')['params'],64)
    geo = bank.stream(w,(0,0,0),(corpus/'geo').read_bytes(),header)
    r.check(len(geo)==42267)
    packet = geo + packet[-496323-22826:]
    src,trie = render(mode)
    (w/'backoff.h').write_text(trie)
    subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    with forecast.open('rb') as f:
        groups=json.loads(subprocess.check_output([w/'trace','0','8'],cwd=w,stdin=f))
    if reader_edit is not None:
        reader = w/'reader'
        reader.write_text(reader_edit(reader.read_text()))
    rows = [link(w,packet,cols,src)[1] for cols in (True,False)]
    (w/'results.json').write_text(json.dumps(dict(rows=rows)))
    out = root/(mode+'-keys')
    layouts = repack.run(out,w,mode,render)['rows']
    best = min(layouts,key=lambda x:x['total'])
    if mode == 'incumbent':
        r.check(best['sha']==CONTROL and best['total']==569173)
    r.check(digest(out/'winner.run')==best['sha'])
    report = dict(name=mode, main=rows[0]['main'], fixed=61369, layouts=layouts,
                  forecast=digest(forecast), stats=stats, groups=groups, build=r.elapsed(t),
                  build_peak_KiB=resource.getrusage(-1).ru_maxrss)
    (root/(mode+'.json')).write_text(json.dumps(report,indent=2))
    return report


def verify(root, corpus, row):
    target = b''.join((corpus/line.split()[1]).read_bytes() for line in
                      (r.X.parent/'calgary.sha256').read_text().splitlines())
    path = root/(row['name']+'-keys')/'winner.run'
    best = min(row['layouts'],key=lambda x:x['total'])
    return dict(recover(path,target,best["sha"]),sha=best["sha"])


def price(rows):
    r.check([row['name'] for row in rows]==list(MENU))
    return min(((row['name'],x) for row in rows for x in row['layouts']),
               key=lambda pair:pair[1]['total'])


def run(root, seed, corpus, trace):
    root,seed,corpus,trace = (p.resolve() for p in (root,seed,corpus,trace))
    root.mkdir(mode=0o700)
    report = dict(setup=base_forecast(root,trace),rows=[])
    for mode in MENU:
        row = offer(root,seed,corpus,root/'forecast',mode)
        row['native'] = verify(root,corpus,row)
        report['rows'].append(row)
        (root/'report.json').write_text(json.dumps(report,indent=2))
    name,layout = price(report['rows'])
    path = root/'best.run'
    shutil.copyfile(root/(name+'-keys')/'winner.run',path)
    path.chmod(0o700)
    r.check(digest(path)==layout['sha'])
    return report


def certificate(rows):
    pairs = ',\n  '.join(f"({row['main']}, {item['packed']})"
                          for row in rows for item in row['layouts'])
    best = min(x['total'] for row in rows for x in row['layouts'])
    return f"""import Std

namespace MinArc.DirectPrices
def measured : List (Nat × Nat) := [
  {pairs}]

-- Arithmetic, packed reader (including first 4800 GEO bytes), and fixed tail.
def cost (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
def prices := measured.map cost

theorem checked : prices.length = 12 ∧ {best} ∈ prices ∧
    prices.all (fun n => decide ({best} ≤ n)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ measured) : {best} ≤ cost x := by
  have h : cost x ∈ prices := List.mem_map.mpr ⟨x,hx,rfl⟩
  exact of_decide_eq_true (List.all_eq_true.mp checked.2.2 _ h)

theorem strictGain (main packed : Nat) :
    cost (main,packed) < 569173 ↔ main + packed ≤ 507803 := by
  simp only [cost]
  omega
end MinArc.DirectPrices
"""


def audit(data=None):
    if data is None:
        data = json.loads((HERE/'direct.json').read_text())
    rows = data['rows']
    name, selected = price(rows)
    r.check(rows[0]['forecast']==PIN)
    r.check(rows[0]['main']==493023)
    r.check(rows[0]['layouts'][0]['sha']==CONTROL)
    for row in rows:
        r.check(row['fixed']==61369)
        r.check([x['coded'] for x in row['groups']]==[15875936,2138496])
        r.check(row['groups'][1]==rows[0]['groups'][1])
        layouts = row['layouts']
        r.check([(x['columns'],x['key']) for x in layouts] ==
                [(True,0),(True,87),(False,0),(False,87)])
        for x in layouts:
            r.check(x['total']==row['main'] + row['fixed'] + x['packed'])
            r.check(len(bytes.fromhex(x['sha']))==32)
        if row['name'] != 'incumbent':
            s = row['stats']
            r.check(s['repeats']==[211127,96030,49784] and s['types']==22264)
            r.check(len(s['votes'])==3 and min(s['votes'])>0 and s['changed']>0)
        native = row['native']
        r.check(native['exact'] is True and native['size']==3141622)
        r.check(native['output']=='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        r.check(native['sha']==min(layouts,key=lambda x:x['total'])['sha'])
        r.check(all(native[k] > 0 for k in ('user','wall','peak_KiB')))
    r.check((HERE/'DirectPrices.lean').read_text()==certificate(rows))
    return dict(name=name, **selected)
