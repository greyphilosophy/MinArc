"""Reuse the exact match pointer on approximate continuations."""
from pathlib import Path
import json
import argparse
import subprocess
import tempfile
import shutil
import boot
from knowledge import HERE, rel, prev, r, f, selected, receipt, N, SAMPLE, OLD

BOOT = rel.load(HERE,'boot')
MASKS = BOOT['rows'][BOOT['selected']-1]['masks']
TAP = 'int anchor,support,lagPtr,lagLen;\n'
SAVE = 'anchor=lagPtr;support=lagLen;lagPtr=ptr;lagLen=res;\n'
NAMES = ['control','one-bit','broken-byte','substitution','insertion','deletion','combined']


def tap(src):
    return r.once(src,'h=(h*7976+b1+1)',SAVE+'h=(h*7976+b1+1)')


def extract(src):
    buf = src[src.index('class Buf{'):src.index('class Ilog{')]
    match = src[src.index('int h,ptr,len,res;'):src.index('void picm(')]
    return buf+TAP+tap(match)


def prepare(w,archive,corpus,old):
    start = r.clock()
    boot.verify_path(BOOT)
    base = w/'base'
    base.mkdir()
    _,blob,_,_ = prev.prepare(base,archive,corpus,old)
    (w/'match.inc').write_text(extract((base/'0/decoder.cpp').read_text()))
    (w/'geo').write_bytes(blob[-563750:-521167])
    (w/'pic').write_bytes(blob[-18275:])
    for src in ['b','c','c.dat','d.c','side.bin']:
        shutil.copy(base/src,w/src)
    out = r.elapsed(start)
    (w/'prepare.json').write_text(json.dumps(out))
    return out


def compile_host(w,name):
    subprocess.run(['g++','-std=c++17','-O3','-fwrapv','-I',w,HERE/(name+'.cpp'),
                    '-o',name],cwd=w,check=True)


def trace_pass(w,trace,n):
    start = r.clock()
    if n==SAMPLE:
        compile_host(w,'match_trace')
    data = trace.read_bytes()[:2*n]
    if r.digest(data)!=OLD['prefix' if n==SAMPLE else 'trace']['sha256']:
        raise ValueError('wrong cached decisions')
    text = subprocess.check_output([w/'match_trace',str(n)],input=data).decode()
    rows = []
    for line in text.splitlines():
        i,t,k,count,delta = line.split()
        rows.append(dict(key=[int(i),int(t),int(k)],changed=int(count),bits=float(delta)))
    a = dict(rows=rows,timing=r.elapsed(start))
    (w/f'gain{n}.json').write_text(json.dumps(a))
    return a


def survivors(rows):
    return [[0,0,0]]+[max((x for x in rows if x['key'][0]==m),
                          key=lambda x:(x['bits'],x['key'][2],x['key'][1]))['key'] for m in range(1,7)]


def menu(prefix,full):
    # Keep each prefix winner and recover any better full-trace setting.
    return list(dict.fromkeys(tuple(k) for rows in (prefix,full)
                              for k in survivors(rows) if k[0]==0 or k[-1]!=11))


def modify(src,key):
    policy,threshold,shift = key
    if not policy:
        return src
    if policy>2:
        src = tap(src)
        declarations = TAP
    else:
        declarations = 'static constexpr int anchor=0,support=0;\n'
    src = r.once(src,'int h,ptr,len,res;',declarations+'int h,ptr,len,res;')
    src = r.once(src,'#include "expert.h"','#include "expert.h"\n#include "approximate.h"')
    return r.once(src,'return Expert::forecast(f);',
                  f'return adjustMatch(Expert::forecast(f),matchVote({policy},{threshold}),{shift});')


def job(task):
    root,trace,index,key = task
    start = r.clock()
    w = root/f'case{index}'
    w.mkdir(exist_ok=True)
    for name in ['b','c','c.dat','side.bin']:
        shutil.copy(root/name,w/name)
    timings = []
    stats = []
    for decode in (0,1):
        t = r.clock()
        with trace.open('rb') as file:
            out = subprocess.check_output([root/'match_code',str(decode),*map(str,key)],
                                          stdin=file,cwd=w,text=True)
        timings.append(r.elapsed(t))
        stats.append(out)
    if stats[0]!=stats[1]:
        raise ValueError('encoder and decoder differ')
    count,bits = stats[0].split()
    main = (w/'main').read_bytes()
    patch = selected(receipt(4))['key']
    mod = f.patch_adapter(f.signal_reader(rel.RECIPE),patch)
    blob,meta = f.build(w,(root/'d.c').read_text(),main,lambda src:modify(mod(src),key),
                        pic=(root/'pic').read_bytes(),geo=(root/'geo').read_bytes(),
                        spatial=f.patch_view(patch),geo_defs=f.numeric(w,selected(receipt(6))['key']),
                        flags=prev.OLD['flags'])
    tail = len(main)+61760
    head = blob[:-tail]
    boot.host(w,len(head))
    packed = boot.compress(w,r.normalize(head[:-4800])+head[-4800:],MASKS)
    image = boot.build(w,blob,packed,tail,masks=MASKS)
    if not index and r.digest(image)!=BOOT['image']:
        raise ValueError('wrong compact control')
    (w/'candidate').write_bytes(image)
    return dict(key=list(key),changed=int(count),bits=float(bits),main=len(main),
                payload=r.digest(main),inner=meta['inner'],packed=len(packed),
                loader=len(image)-tail-len(packed),total=len(image),sha256=r.digest(image),
                encode=timings[0],decode=timings[1],timing=r.elapsed(start))


def bench(w,trace,jobs):
    from concurrent.futures import ProcessPoolExecutor
    start = r.clock()
    compile_host(w,'match_code')
    prefix,full = [rel.load(w,f'gain{n}') for n in (SAMPLE,N)]
    keys = menu(prefix['rows'],full['rows'])
    rows = []
    with ProcessPoolExecutor(jobs) as pool:
        for row in pool.map(job,[(w,trace,i,k) for i,k in enumerate(keys)]):
            print(row['key'],row['main'],row['total'],flush=True)
            rows.append(row)
    a = dict(screen=prefix,full=full,rows=rows,jobs=jobs,prepare=rel.load(w,'prepare'),
             index=min(range(len(rows)),key=lambda i:rows[i]['total']),build=r.elapsed(start))
    (w/'build.json').write_text(json.dumps(a))
    return a


def validate(a):
    import math
    boot.verify_path(BOOT)
    expected = [[i,t,k] for i in range(1,7) for t in (2,4,6,8) for k in (3,5,7,9,11)]
    for phase,n in [('screen',SAMPLE),('full',N)]:
        records = a[phase]['rows']
        if [x['key'] for x in records]!=expected:
            raise ValueError('incomplete screen')
        if any(not 0<=x['changed']<=n or not math.isfinite(x['bits']) or
               (x['key'][2]==11 and (x['changed'] or x['bits'])) for x in records):
            raise ValueError('invalid score')
    keys = menu(a['screen']['rows'],a['full']['rows'])
    rows = a['rows']
    if [tuple(x['key']) for x in rows]!=keys:
        raise ValueError('survivor set')
    if (rows[0]['sha256']!=BOOT['image'] or rows[0]['inner']!=prev.OLD['inner']
            or rows[0]['payload']!=selected(OLD)['recode']['digest']):
        raise ValueError('control')
    full = {tuple(x['key']):x for x in a['full']['rows']}
    full[(0,0,0)] = dict(bits=0,changed=0)
    for x in rows:
        ref = full[tuple(x['key'])]
        if (x['changed']!=ref['changed'] or x['bits']!=ref['bits'] or
                x['loader']!=1117+len(boot.encode(MASKS)) or
                x['total']!=x['main']+61760+x['packed']+x['loader']):
            raise ValueError('recode disagreement')
        for field in ('payload','inner','sha256'):
            if len(bytes.fromhex(x[field]))!=32:
                raise ValueError('digest')
    if a['index']!=min(range(len(rows)),key=lambda i:rows[i]['total']):
        raise ValueError('wrong winner')


def certificate(a):
    validate(a)
    source = (HERE/'Approximate.lean').read_text()
    for name in ['Boot','Frontier']:
        source += '\n'+(HERE/f'{name}.lean').read_text().removeprefix('import Std')
    rows = a['rows']
    n = selected(a)['total']
    entries = ',\n'.join(f"⟨{i},{x['main']},37783,18275,{x['packed']},{x['loader']},{x['total']}⟩"
                         for i,x in enumerate(rows))
    prior = ','.join(f"Boot.cost {x['digits']} {x['packed']}" for x in BOOT['rows'])
    source += f"""
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000
def previous14 := [{prior}]
theorem boot14 : Boot.best 573498 previous14 = 573115 := by decide
def rows14 : List Frontier.Row := [{entries}]
theorem check14 : Frontier.check rows14 {len(rows)} {a['index']} {n} 573115 = true := by decide
theorem measured14 : Frontier.Minimum (Frontier.admissible {len(rows)} rows14) {n} :=
  (Frontier.minimum rows14 _ _ _ _ check14).2
def prices14 := previous14 ++ rows14.map Frontier.bytes
theorem min14 : Boot.best 573498 prices14 = {n} := by decide
theorem attained14 : {n} ∈ 573498 :: prices14 := by
  rw [← min14]
  exact Boot.attained _ _
theorem bound14 (x : Nat) (hx : x ∈ prices14) : {n} ≤ x := by
  rw [← min14]
  exact Boot.smallest _ _ _ hx
"""
    for phase in ['screen','full']:
        for i in range(1,7):
            xs = [round(x['bits']*1e6) for x in a[phase]['rows'] if x['key'][0]==i]
            source += f"""
example : ({max(xs)} ∈ ({xs} : List Int)) ∧
  ({xs} : List Int).all (fun v => decide (v ≤ {max(xs)})) = true := by decide
"""
    return source


def prove(a):
    t = r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],input=certificate(a),
                   text=True,check=True)
    return r.elapsed(t)


def costs(a):
    parts = {k:a[k]['cpu_s'] for k in ['prepare','build','proof','verification']}
    parts.update({k:a[k]['timing']['cpu_s'] for k in ['screen','full']})
    return dict(**parts,total=round(sum(parts.values()),6))


def check(a):
    validate(a)
    v = a['verified']
    if (v['image_sha256']!=selected(a)['sha256'] or v['output_sha256']!=prev.TARGET
            or v['output_bytes']!=3141622 or v['members']!=OLD['verified']['members']
            or costs(a)!=a['cpu']):
        raise ValueError('verification or CPU mismatch')


def finish(w,corpus,output):
    import verify_frontier
    a = rel.load(w,'build')
    a['proof'] = prove(a)
    t = r.clock()
    row = selected(a)
    image = (w/f"case{a['index']}"/'candidate').read_bytes()
    if len(image)!=row['total'] or r.digest(image)!=row['sha256']:
        raise ValueError('ELF identity')
    a['reuse'] = row['sha256']==BOOT['image']
    if a['reuse']:
        target = bytearray()
        for x in OLD['verified']['members']:
            data = (corpus/x['name']).read_bytes()
            if r.digest(data)!=x['sha256'] or len(data)!=x['size'] or len(target)!=x['offset']:
                raise ValueError('member boundary')
            target.extend(data)
        if r.digest(target)!=BOOT['output'] or len(target)!=BOOT['size']:
            raise ValueError('prior replay')
        a['verified'] = dict(image_sha256=BOOT['image'],output_sha256=BOOT['output'],
                             output_bytes=BOOT['size'],members=OLD['verified']['members'],
                             timing=BOOT['replay'])
    else:
        a['verified'] = verify_frontier.verify(image,corpus,row)
    r.s.write(output,image)
    a['verification'] = r.elapsed(t)
    a['cpu'] = costs(a)
    check(a)
    return a


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command',required=True)
    run = commands.add_parser('bench')
    for arg in ['trace','archive','corpus','round10']:
        run.add_argument(arg,type=Path)
    run.add_argument('--jobs',type=int,default=1)
    run.add_argument('--output',required=True,type=Path)
    run.add_argument('--receipt',required=True,type=Path)
    audit = commands.add_parser('check')
    audit.add_argument('--receipt',type=Path,default=HERE/'round14.json')
    args = cli.parse_args()
    if args.command=='check':
        a = json.loads(args.receipt.read_text())
        check(a)
        print(prove(a))
    else:
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            prepare(w,args.archive,args.corpus,args.round10)
            for n in [SAMPLE,N]:
                print(survivors(trace_pass(w,args.trace,n)['rows']),flush=True)
            bench(w,args.trace,args.jobs)
            a = finish(w,args.corpus,args.output)
            args.receipt.write_text(json.dumps(a,separators=(',',':'))+'\n')
    print(selected(a),a['cpu'])


if __name__=='__main__':
    main()
