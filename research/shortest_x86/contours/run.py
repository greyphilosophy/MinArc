"""MinArc x86-64 raster ports. Reuse only a hash-pinned Calgary checkpoint."""
from concurrent.futures import ProcessPoolExecutor
import json
import resource
from pathlib import Path
import subprocess
import sys
from ..sharing import run as r
from ..champions import universe, native
from ..tempering import audit
from ..tempering.global_fit import configure
from ..vocabulary.models import generate

HERE = Path(__file__).resolve().parent
RASTER = r.X/'dequant/stream/src/raster.h'
PLANS = ('base','trajectory','contours','extended','wide','joint','compact','cross',
         'slow-base','slow-trajectory','slow-extended','slow-joint','slim','slow-slim')
MASK = dict(zip(PLANS,(0,2,1,3,4,7,8,24,0,2,3,7,32,32)))
GEO, MAIN, SIDE, PIC = 42267, 493831, 4573, 18253
PIN = json.loads((r.X/'followers/large-native.json').read_text())
CROSS = json.loads((r.X/'vocabulary/native.json').read_text())
SECOND = 493761


def digest(data):
    return r.sha256(data).hexdigest()


def model(name):
    mask = MASK[name]
    src = RASTER.read_text()
    if name.startswith('slow-'):
        r.check(src.count('Gain=RASTER_RATE;')==1)
        src=src.replace('Gain=RASTER_RATE;', 'Gain=RASTER_RATE+1;')
    if not mask:
        return src
    def sub(old,new,count=1):
        nonlocal src
        r.check(src.count(old)==count)
        src=src.replace(old,new)
    if mask&40:
        count=44 if mask&32 else 46 if mask&16 else 34
        sub('Features=28;',f'Features={count};')
        sub('        Byte *rows[Features];',
            (HERE/('slim.inc' if mask&32 else 'compact.inc')).read_text()+'        Byte *rows[Features];')
        return f'#define LAND {mask}\n'+src
    count = 28 + 48*bool(mask&1) + 24*bool(mask&2)
    sub('Features=28;',f'Features={count};')
    sub('        Byte *rows[Features];',
        '        // landmarks\n'+(HERE/'landmarks.inc').read_text()+'        Byte *rows[Features];')
    sub('        if(active)patch::learn(bit);',
        (HERE/'learn.inc').read_text()+'        if(active)patch::learn(bit);')
    if mask&4:
        sub('Features+2','Features+3',4)
        sub('        for(int j=Features;', '        x[Features+2]=activation/16;\n        for(int j=Features;')
    return f'#define LAND {mask}\n'+src


def init(w,expert_name='large'):
    geo=configure(w,audit.read('descent')['winner'],audit.read('pool')['params'],64)
    (w/"composition.h").write_text(geo)
    expert,trie=generate(expert_name)
    (w/'backoff.h').write_text(trie)
    (w/'adaptive_expert.h').write_text(expert)


def reader(w,columns,main=MAIN):
    text=r.decoder(w,main,columns)
    return text.replace('cursor=42581;',f'cursor={GEO};').replace(
        f'packet+{42581+main}',f'packet+{GEO+main}')


def recode(w,raw):
    flags=reader(w,True).split('#include "raster.h"')[0].replace('#include "composition.h"','')
    (w/'driver.cpp').write_text('#include <cstdio>\n'+flags+"""
#include "raster.h"
static unsigned char page[513216],bytes[1048576];
int main(){
#ifdef PACK_FIELDS
 if(fread(page,1,sizeof page,stdin)!=sizeof page)return 1;
 raster::run(page,sizeof page,216,nullptr);
#else
 if(!fread(bytes,1,sizeof bytes,stdin))return 1;
 raster::run(page,sizeof page,216,bytes);
 fwrite(page,1,sizeof page,stdout);
#endif
}
""")
    result={}
    for op in ('encode','decode'):
        enc=op=='encode'
        for what in ('build','run'):
            start=r.clock()
            if what=='build':
                subprocess.run(['g++','-O3','-fwrapv','-I',r.X,
                                *(['-DPACK_FIELDS'] if enc else []),'driver.cpp','-o','page'],cwd=w,check=True)
            else:
                out=subprocess.check_output([w/'page'],input=raw if enc else coded)
                if enc:
                    coded=out if out.endswith(bytes(4)) else out+bytes(4)
                    r.check(len(coded)<1048576)
                else:
                    r.check(out==raw)
            result[op+'_'+what]=r.elapsed(start)
    return coded,result


def build(w,packet,columns,main=MAIN):
    inner=r.image(w,reader(w,columns,main),packet)
    best=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks=r.parse_masks(bytes.fromhex(best['digits']))
    elf,packed,count=r.outer(w,inner,packet[4800:],masks)
    elf=r.compact(elf,masks,count)
    r.check(r.handoff(elf)==inner)
    r.check(len(elf)==1080+packed+len(packet)-4800-4)
    return elf,packed


def evaluate(args):
    w,name,raw,original=args
    w.mkdir()
    start=r.clock()
    init(w)
    (w/'raster.h').write_text(model(name))
    coded,cost=recode(w,raw)
    if name=='base':
        r.check(coded==original[-PIC:])
    rows=[]
    for columns in (True,False):
        t=r.clock()
        elf,packed=build(w,original[:-PIC]+coded,columns)
        row=dict(name=name,columns=columns,pic=len(coded),packed=packed,total=len(elf),
                 sha=digest(elf),stream=digest(coded),link=r.elapsed(t))
        if columns:
            row.update(cost)
        rows.append(row)
        print(name,columns,len(coded),packed,len(elf),flush=True)
        (w/('columns.run' if columns else 'rows.run')).write_bytes(elf)
    rows[0].update(pair_cost=r.elapsed(start),peak_kib=resource.getrusage(-1).ru_maxrss)
    (w/'pair.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows


def bench(w,control,corpus):
    start=r.clock()
    w.mkdir()
    paths=[line.split()[1] for line in (r.X.parent/'calgary.sha256').read_text().splitlines()]
    files={n:(corpus/n).read_bytes() for n in paths}
    universe.verify_output(files)
    blob=control.read_bytes()
    r.check(digest(blob)==PIN['sha'] and len(blob)==569632)
    original=r.handoff(blob)[-(GEO+MAIN+SIDE+PIC):]
    report=dict(control=PIN['sha'],output=digest(b''.join(files.values())),setup=r.elapsed(start),rows=[])
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[(w/name,name,files['pic'],original) for name in PLANS]
        for rows in pool.map(evaluate,jobs):
            report['rows'].extend(rows)
    r.check((w/'base/columns.run').read_bytes()==blob)
    best=min(report['rows'],key=lambda v:v['total'])
    winner=(w/best['name']/('columns.run' if best['columns'] else 'rows.run')).read_bytes()
    r.check(digest(winner)==best['sha'])
    report['cost']=r.elapsed(start)
    (w/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    exe=w/'winner.run'
    exe.write_bytes(winner)
    exe.chmod(0o700)
    native.verify_pinned(exe,corpus,w/'native.json',len(winner),digest(winner))
    verify(report,json.loads((w/'native.json').read_text()))
    (w/'Prices.lean').write_text(prices(report['rows']))


def price(pic,packed,main=MAIN):
    # The loader supplies exactly the four trailing zeros.
    if not (type(pic) is int and pic>=4 and type(packed) is int and packed>0):
        raise ValueError('invalid byte count')
    return 1080+packed+(GEO-4800)+main+SIDE+pic-4


def verify(report,replay,second=False):
    pin,main,total=(CROSS,SECOND,569579) if second else (PIN,MAIN,569632)
    rows=report['rows']
    r.check(report['control']==pin['sha'] and report['output']==pin['output'])
    r.check([(v['name'],v['columns']) for v in rows]==
            [(name,c) for name in PLANS for c in (True,False)])
    r.check(rows[0]['sha']==pin['sha'] and rows[0]['total']==total)
    for i,v in enumerate(rows):
        r.check(type(v['columns']) is bool and v['total']==price(v['pic'],v['packed'],main))
        r.check(len(bytes.fromhex(v['sha']))==len(bytes.fromhex(v['stream']))==32)
        if i%2:
            r.check(v['stream']==rows[i-1]['stream'] and v['pic']==rows[i-1]['pic'])
    best=min(rows,key=lambda v:v['total'])
    check_replay(best,replay)
    return best


def check_replay(best,replay):
    r.check(replay['native'] is True and replay['exact'] is True and replay['status']==0 and
            replay['size']==PIN['size'] and replay['output']==PIN['output'] and
            replay['sha']==best['sha'])


def prices(rows,combined=()):
    pairs=',\n  '.join(f"({m}, {v['pic']}, {v['packed']})"
                        for m,group in ((MAIN,rows),(SECOND,combined)) for v in group)
    n=min(v['total'] for group in (rows,combined) for v in group)
    enabled=[i for i,v in enumerate([*rows,*combined]) if MASK[v['name']]]
    lowest=min([*rows,*combined][i]['total'] for i in enabled)
    return f"""import Port
namespace RasterPort
def measured : List (Nat × Nat × Nat) := [
  {pairs}]
def totals := measured.map fun p => cost p.1 p.2.1 p.2.2
theorem witness : measured.length = {len(rows)+len(combined)} ∧ {n} ∈ totals ∧
    totals.all (fun p => decide ({n} ≤ p)) = true := by decide
theorem minimum (p : Nat) (h : p ∈ totals) : {n} ≤ p :=
  of_decide_eq_true (List.all_eq_true.mp witness.2.2 p h)
def enabled := ({enabled} : List Nat).map fun i => totals[i]?.getD 0
theorem portMinimum : {lowest} ∈ enabled ∧
    enabled.all (fun p => decide ({lowest} ≤ p)) = true := by decide
end RasterPort
"""


def audit_results():
    report=json.loads((HERE/'results.json').read_text())
    replay=json.loads((HERE/'native.json').read_text())
    best=verify(report,replay)
    second=json.loads((HERE/'combined.json').read_text())
    replay2=json.loads((HERE/'combined-native.json').read_text())
    best2=verify(second,replay2,True)
    for v,u in zip(report['rows'],second['rows']):
        r.check(v['stream']==u['stream'] and v['pic']==u['pic'])
    best=min((best,best2),key=lambda v:v['total'])
    enabled=min((v for v in report['rows']+second['rows'] if MASK[v['name']]),
                key=lambda v:v['total'])
    failed=json.loads((HERE/'interruptions.json').read_text())
    r.check([x['sha'] for x in failed]==[PIN['sha'],CROSS['sha']]+[enabled['sha']]*4)
    for x in failed:
        r.check(x['exact'] is False and x['status']==-9 and x['size']==0)

    family='cross4096' if best is best2 else 'large'
    r.check(prices(report['rows'],second['rows'])==(HERE/'Prices.lean').read_text())
    return dict(family=family,port=enabled['name'],port_bytes=enabled['total'],port_native_verified=False,
                name=best['name'],columns=best['columns'],total=best['total'],
                sha=best['sha'],output=replay['output'],candidates=2*len(report['rows']))


if __name__=='__main__':
    bench(*(Path(v).resolve() for v in sys.argv[1:]))
