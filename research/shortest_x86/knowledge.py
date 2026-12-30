"""Separate predictor discovery from the shipped program. See KNOWLEDGE.md."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import zlib

import relations as rel
from relations import HERE, N, SAMPLE, receipt, selected, r, f, prev
OLD = receipt(12)
NAMES = rel.NAMES[1:]


def compile_tool(w,name):
    subprocess.run(['g++','-O3','-std=c++17','-ffp-contract=off',HERE/(name+'.cpp'),
                    '-I',w,'-o',name],cwd=w,check=True)


def evidence(w,trace,n):
    start = r.clock()
    if n==SAMPLE:
        compile_tool(w,'evidence')
    with trace.open('rb') as file:
        digest = hashlib.file_digest(file,'sha256').hexdigest()
        if digest!=OLD['prefix' if n==SAMPLE else 'trace']['sha256']:
            raise ValueError('wrong cached probability trace')
        file.seek(0)
        out = subprocess.check_output(['./evidence',str(n)],stdin=file,cwd=w,text=True)
    rows = [line.split() for line in out.splitlines()]
    blocks = [list(map(float,row)) for row in rows[:-5]]
    if len(blocks)!=(n+65535)//65536 or (w/'events').stat().st_size!=12*n:
        raise ValueError('missing decisions')
    stats = []
    for row in rows[-5:]:
        a,b,*pairs = map(int,row)
        stats.append(dict(changed=a,better=b,overlap=pairs[::2],different=pairs[1::2]))
    gain = [math.fsum(col) for col in zip(*blocks)]
    report = dict(trace=digest,n=n,gain=gain,blocks=blocks,stats=stats,timing=r.elapsed(start))
    (w/'events').rename(w/f'events{n}')
    (w/f'evidence{n}.json').write_text(json.dumps(report))
    return report


def winner(gain):
    return min(range(len(gain)),key=lambda m:(-gain[m],m.bit_count(),m))


def distill(w,screen):
    import numpy as np
    start = r.clock()
    x = np.memmap(w/f'events{SAMPLE}',np.int16,'r',shape=(SAMPLE,6))
    v = x[:,0].astype(np.int32)
    p,y = v>>1,v&1
    mask = winner(screen['gain'])
    teacher = (p+x[:,[i+1 for i in range(5) if mask>>i&1]].sum(axis=1)).clip(0,4095)
    # Student sees only the base probability and previously decoded mistakes.
    errors = y^(p>>11)
    hist = np.zeros_like(p)
    for lag in range(1,9):
        hist[lag:] |= errors[:-lag]<<(lag-1)
    fit = slice(0,SAMPLE//2)
    test = slice(SAMPLE//2,None)
    def score(q):
        return np.where(y,2*q+1,8191-2*q)
    models = []
    for bits in (2,4,6,8):
        for context in (0,1):
            keys = (p>>(12-bits)) ^ (hist&((1<<bits)-1) if context else 0)
            counts = np.bincount(keys[fit],minlength=1<<bits)
            sums = np.bincount(keys[fit],(teacher-p)[fit],minlength=1<<bits)
            table = np.rint(sums/np.maximum(counts,1)).clip(-127,127).astype(np.int32)
            q = (p+table[keys]).clip(0,4095)
            sse = int(((q[test]-teacher[test])**2).sum())
            gain = float(np.log2(score(q)[test]/score(p)[test]).sum())
            models.append(dict(bits=bits,context=context,table=table.tolist(),sse=sse,gain=gain))
    active = [i for i,m in enumerate(models) if any(m['table'])]
    i = min(active or [0],key=lambda i:(models[i]['sse'],models[i]['bits'],i))
    result = dict(mask=mask,student=i,models=models,base_sse=int(((p[test]-teacher[test])**2).sum()),
                  timing=r.elapsed(start))
    (w/'student.json').write_text(json.dumps(result))
    return result


def student_code(plan):
    model = plan['models'][plan['student']]
    table = ','.join(map(str,model['table']))
    bits = model['bits']
    hist = f'^(history&{(1<<bits)-1})' if model['context'] else ''
    return f'''struct Student {{
    unsigned history,guess;
    unsigned forecast(unsigned p){{
        static const signed char table[]={{{table}}};
        guess=p>>11;
        return bounded(int(p)+table[(p>>{12-bits}){hist}]);
    }}
    void learn(unsigned label){{history=history*2+(label^guess);}}
}};
'''


def adapter(m):
    if m<32 and m.bit_count()<=1:
        i = m.bit_length()
        return rel.adapter(i,OLD['rows'][i]['key'])

    def apply(src):
        spec = '#include "student.inc"\nstatic Student team;' if m==32 else f'static Team<{m}> team;'
        src = r.once(src,'struct ExpertView: Expert {',
                     '#include "knowledge.h"\n'+spec+'''
struct ExpertView: Expert {
    void learn(unsigned label){
        team.learn(label);
        Expert::learn(label);
    }''')
        return r.once(src,'return Expert::forecast(f);',
                      'return team.forecast(Expert::forecast(f));')
    return apply


def price_job(task):
    import shutil
    root,m = task
    t = r.clock()
    w = root/f'trial{m}'
    w.mkdir(exist_ok=True)
    for name in ['side.bin','learned.inc','b','student.inc','c.dat','c']:
        shutil.copy(root/name,w/name)
    with (root/f'events{N}').open('rb') as events:
        gain = float(subprocess.check_output([root/'price_knowledge',str(m)],cwd=w,stdin=events))
    main = (w/'main').read_bytes()
    ac = r.elapsed(t)
    geo,pic = (root/'geo').read_bytes(),(root/'pic').read_bytes()
    patch = selected(receipt(4))['key']
    mod = f.patch_adapter(f.signal_reader(rel.RECIPE),patch)
    apply = adapter(m)

    def change(code):
        out = mod(code)
        return apply(out) if apply else out

    blob,meta = f.build(w,(root/'d.c').read_text(),main,change,pic=pic,geo=geo,
                        spatial=f.patch_view(patch),geo_defs=f.numeric(w,selected(receipt(6))['key']),
                        flags=prev.OLD['flags'])
    shutil.copy(root/'masks.inc',w/'0/masks.inc')
    image,price = r.rec.wrap(w/'0',blob,len(main)+61760,3,r.normalize,
                             mixed=True,extra=4800,custom_masks=True)
    (w/'candidate').write_bytes(image)
    return dict(id=m,main=len(main),payload=r.digest(main),gain=gain,
                reader=price['compressed'],bootstrap=price['bootstrap'],
                inner=meta['inner'],sha256=r.digest(image),total=len(image),
                recode=ac,timing=r.elapsed(t))


def bench(w,archive,corpus,old,jobs):
    from concurrent.futures import ProcessPoolExecutor
    start = r.clock()
    # Pin the historical packet, then change only the main stream and its reader.
    base = w/'base'
    base.mkdir(exist_ok=True)
    _,blob,meta,_ = prev.prepare(base,archive,corpus,old)
    import shutil
    for name in ['b','d.c','learned.inc','side.bin','c.dat','c']:
        shutil.copy(base/name,w/name)
    (w/'geo').write_bytes(blob[-563750:-521167])
    (w/'pic').write_bytes(blob[-18275:])
    rel.digit_masks(base)
    shutil.copy(base/'0/masks.inc',w/'masks.inc')
    (w/'student.inc').write_text(student_code(rel.load(w,'student')))
    compile_tool(w,'price_knowledge')
    setup = r.elapsed(start)
    with ProcessPoolExecutor(jobs) as pool:
        rows = []
        for row in pool.map(price_job,[(w,i) for i in range(33)]):
            print(row['id'],row['main'],row['total'],flush=True)
            rows.append(row)
    a = dict(rows=rows,index=min(range(33),key=lambda i:rows[i]['total']),
             jobs=jobs,setup=setup,build=r.elapsed(start))
    (w/'build.json').write_text(json.dumps(a))
    return a


def expression(mask):
    # Canonical form for sums of independent deltas, clipped only once.
    # Addition commutes but duplicates must retain their multiplicity.
    return tuple(sorted(NAMES[i] for i in range(5) if mask>>i&1))


def equivalent(stats,i,j):
    return stats[i]['different'][j]==0


def pruning(a):
    gain = a['gain']
    edges = []
    for m in range(32):
        for i in range(5):
            if m>>i&1:
                reduced = m^(1<<i)
                edges.append([m,i,gain[m]-gain[reduced]])
    # Report the best subset for every permitted set, even when a single
    # deletion would fail. Only deployment, never discovery, is pruned.
    keep = []
    for m in range(32):
        options = [i for i in range(32) if i&m==i]
        keep.append(min(options,key=lambda i:(-gain[i],i.bit_count(),i)))
    return dict(edges=edges,keep=keep)


def record(w,db_path,n,corpus='Calgary'):
    import numpy as np
    from contextlib import closing
    start = r.clock()
    a = rel.load(w,f'evidence{n}')
    raw = w/f'events{n}'
    recipe = dict(names=NAMES,shifts=[14,11,11,14,14],format='le-i16-v1',
                  implementation=r.digest((HERE/'knowledge.h').read_bytes()+
                                          (HERE/'relation.h').read_bytes()+
                                          (HERE/'evidence.cpp').read_bytes()))
    key = r.digest(json.dumps([a['trace'],recipe],sort_keys=True).encode())
    hashes = [hashlib.sha256() for _ in range(5)]
    with closing(sqlite3.connect(db_path)) as db,db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS run(id TEXT PRIMARY KEY, corpus TEXT, recipe TEXT, report TEXT);
        CREATE TABLE IF NOT EXISTS block(run TEXT, first INTEGER, content BLOB, digest TEXT,
          PRIMARY KEY(run,first));
        CREATE TABLE IF NOT EXISTS deployment(run TEXT, receipt TEXT, details TEXT,
          PRIMARY KEY(run,receipt));
        """)
        # Chunk boundaries match the gain ledger. Column-major compression
        # keeps zero-heavy deltas separate from the much denser label stream.
        original = hashlib.sha256()
        with raw.open('rb') as file:
            for offset in range(0,n,65536):
                chunk = file.read(65536*12)
                x = np.frombuffer(chunk,'<i2').reshape(-1,6).T.copy()
                original.update(x[0].tobytes())
                for h,col in zip(hashes,x[1:]):
                    h.update(col.tobytes())
                data = x.tobytes()
                db.execute('INSERT OR IGNORE INTO block VALUES (?,?,?,?)',
                           (key,offset,zlib.compress(data,1),r.digest(data)))
        if original.hexdigest()!=a['trace']:
            raise ValueError('trace mismatch')
        a['signatures'] = [h.hexdigest() for h in hashes]
        a['equivalent'] = [[i,j] for i in range(5) for j in range(i)
                           if equivalent(a['stats'],i,j)]
        a['pruning'] = pruning(a)
        a['student'] = rel.load(w,'student')
        a['canonical'] = [expression(i) for i in range(32)]
        db.execute('INSERT OR IGNORE INTO run VALUES (?,?,?,?)',
                   (key,corpus,json.dumps(recipe),json.dumps(a)))
        # Verify the persistent bytes independently of this process's buffer.
        rows = db.execute('SELECT first,content,digest FROM block WHERE run=? ORDER BY first',(key,))
        with raw.open('rb') as file:
            for first,packed,digest in rows:
                data = zlib.decompress(packed)
                if r.digest(data)!=digest or file.tell()!=first*12:
                    raise ValueError('block mismatch')
                if np.frombuffer(data,'<i2').reshape(6,-1).T.tobytes()!=file.read(len(data)):
                    raise ValueError('event replay mismatch')
            if file.tell()!=n*12:
                raise ValueError('incomplete block set')
    info = dict(id=key,signatures=a['signatures'],equivalent=a['equivalent'],
                pruning=a['pruning'],raw_bytes=raw.stat().st_size,timing=r.elapsed(start))
    (w/f'record{n}.json').write_text(json.dumps(info))
    return info


def event(db_path,key,i):
    from contextlib import closing
    import struct
    if i<0:
        raise IndexError(i)
    with closing(sqlite3.connect(f'file:{db_path}?mode=ro',uri=True)) as db:
        row = db.execute('SELECT content,digest FROM block WHERE run=? AND first=?',
                         (key,i-i%65536)).fetchone()
        if not row:
            raise IndexError(i)
        data = zlib.decompress(row[0])
        size = len(data)//12
        if i%65536>=size or r.digest(data)!=row[1]:
            raise ValueError('invalid event')
        v,*delta = [struct.unpack_from('<h',data,2*(size*j+i%65536))[0] for j in range(6)]
        p,y = v>>1,v&1
        scores = [math.log2((2*(p+d)+1 if y else 8191-2*(p+d))/(2*p+1 if y else 8191-2*p))
                  for d in delta]
        return dict(position=i,p=p,label=y,delta=delta,gain_bits=dict(zip(NAMES,scores)))


def inherit(db_path):
    from contextlib import closing
    with closing(sqlite3.connect(f'file:{db_path}?mode=ro',uri=True)) as db:
        # One vote per dataset and recipe, independent of deployment size.
        return [dict(id=k,corpus=c,n=x['n'],best=list(expression(winner(x['gain']))),
                     bits=max(x['gain']),student=x['student']['models'][x['student']['student']])
                for k,c,j in db.execute('SELECT id,corpus,report FROM run ORDER BY id')
                for x in [json.loads(j)]]


def validate(a):
    rows = a['rows']
    if [x['id'] for x in rows]!=list(range(33)):
        raise ValueError('incomplete teams or student')
    if a['index']!=min(range(33),key=lambda i:rows[i]['total']):
        raise ValueError('wrong minimum')
    for i,x in enumerate(rows):
        if x['total']!=x['main']+61760+x['reader']+x['bootstrap']:
            raise ValueError('price')
        if i<32 and abs(a['full']['gain'][i]-x['gain'])>1e-5:
            raise ValueError('prediction mismatch')
        if i<32 and i.bit_count()<=1:
            old = OLD['rows'][6+i.bit_length()]
            if (x['sha256'],x['payload'],x['total'])!=(old['sha256'],old['recode']['digest'],old['total']):
                raise ValueError('round 12 control')
    for name,n,trace in [('screen',SAMPLE,'prefix'),('full',N,'trace')]:
        d = a[name]
        if d['trace']!=OLD[trace]['sha256'] or d['n']!=n or len(d['blocks'])!=(n+65535)//65536:
            raise ValueError('trace')
        if [math.fsum(col) for col in zip(*d['blocks'])]!=d['gain'] or len(d['gain'])!=32:
            raise ValueError('gain totals')
        meta = a[name+'_store']
        if meta['pruning']!=pruning(d):
            raise ValueError('pruning')
        if meta['equivalent']!=[[i,j] for i in range(5) for j in range(i)
                                if equivalent(d['stats'],i,j)]:
            raise ValueError('equivalence')
    plan = a['distillation']
    active = [i for i,m in enumerate(plan['models']) if any(m['table'])]
    expected = min(active or [0],key=lambda i:(plan['models'][i]['sse'],plan['models'][i]['bits'],i))
    if plan['mask']!=winner(a['screen']['gain']) or plan['student']!=expected:
        raise ValueError('student')
    if a['deployment']!=deployment(rows):
        raise ValueError('deployment ablation')


def deployment(rows):
    return [min((i for i in range(32) if i&m==i),key=lambda i:(rows[i]['total'],i.bit_count(),i))
            for m in range(32)]


def certificate(a,history=False):
    validate(a)
    source = rel.certificate(OLD,True) if history else (HERE/'Frontier.lean').read_text()
    source += '\n'+(HERE/'Knowledge.lean').read_text().removeprefix('import Std')
    entries = ',\n'.join(f"⟨{x['id']},{x['main']},37783,18275,{x['reader']},{x['bootstrap']},{x['total']}⟩"
                          for x in a['rows'])
    m = selected(a)['total']
    source += f"""
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000
def rows13 : List Frontier.Row := [{entries}]
theorem check13 : Frontier.check rows13 33 {a['index']} {m} 573498 = true := by decide
theorem measured13 : Frontier.Minimum (Frontier.admissible 33 rows13) {m} :=
  (Frontier.minimum rows13 33 {a['index']} {m} 573498 check13).2
theorem extend13 {{A : Type}} {{prior : A → Nat → Prop}}
    (h : Frontier.Minimum prior 573498) :
    Frontier.Minimum (Frontier.union prior (Frontier.admissible 33 rows13)) {m} :=
  Frontier.expand h check13
"""
    if history:
        source += f"""
def cost13 := Frontier.union cost12 (Frontier.admissible 33 rows13)
theorem min13 : Frontier.Minimum cost13 {m} := extend13 min12
"""
    for name in ['screen','full']:
        scores = [round(x*1e6) for x in a[name]['gain']]
        best = scores[winner(a[name]['gain'])]
        source += f"""
def {name}Scores13 : List Int := {scores}
theorem {name}Best13 : {best} ∈ {name}Scores13 ∧ ∀ x ∈ {name}Scores13, x ≤ {best} :=
  Knowledge.finiteChoice _ _ (by decide) (by decide)
"""
    # Certify every observed marginal sign from the same integer score table.
    for i in range(5):
        pairs = [(j,j+(1<<i)) for j in range(32) if not (j>>i&1)]
        signs = [int(scores[b]>scores[c])-int(scores[b]<scores[c]) for c,b in pairs]
        source += f"""
theorem marginal13_{i} :
    (({pairs} : List (Nat × Nat)).map (fun e =>
      let d := fullScores13[e.2]! - fullScores13[e.1]!
      if d > 0 then (1:Int) else if d < 0 then -1 else 0)) = {signs} := by decide
"""
    plan = a['distillation']
    errors = [m['sse'] for m in plan['models'] if any(m['table'])]
    if errors:
        best = plan['models'][plan['student']]['sse']
        source += f"""
theorem distill13 : ({best} ∈ ({errors} : List Nat)) ∧
    ({errors} : List Nat).all (fun x => decide ({best} ≤ x)) = true := by decide
"""
    return source


def prove(a,history=False):
    start = r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],
                   input=certificate(a,history),text=True,check=True)
    return r.elapsed(start)


def costs(a):
    phases = {k:a[k]['timing']['cpu_s'] for k in
              ['screen','full','screen_store','full_store','distillation']}
    phases.update({k:a[k]['cpu_s'] for k in ['build','proof','verification','publication']})
    return dict(**phases,total=round(sum(phases.values()),6))


def check(a):
    validate(a)
    v = a['verified']
    if (v['image_sha256']!=selected(a)['sha256'] or v['output_sha256']!=prev.TARGET or
            v['output_bytes']!=3141622 or v['members']!=OLD['verified']['members']):
        raise ValueError('replay')
    if a['cpu']!=costs(a):
        raise ValueError('CPU')


def finish(w,corpus,database,output):
    import verify_frontier
    from contextlib import closing
    a = rel.load(w,'build')
    for name,n in [('screen',SAMPLE),('full',N)]:
        a[name] = rel.load(w,f'evidence{n}')
        a[name+'_store'] = rel.load(w,f'record{n}')
    a['distillation'] = rel.load(w,'student')
    a['deployment'] = deployment(a['rows'])
    a['proof'] = prove(a)
    t = r.clock()
    x = selected(a)
    image = (w/f"trial{x['id']}"/'candidate').read_bytes()
    if r.digest(image)!=x['sha256'] or len(image)!=x['total']:
        raise ValueError('wrong file')
    a['reused_replay'] = x['sha256']==OLD['verified']['image_sha256']
    if a['reused_replay']:
        rel.check(OLD)
        a['verified'] = OLD['verified']
        target = bytearray()
        for row in a['verified']['members']:
            raw = (corpus/row['name']).read_bytes()
            if row['offset']!=len(target) or len(raw)!=row['size'] or r.digest(raw)!=row['sha256']:
                raise ValueError('member')
            target.extend(raw)
        if r.digest(target)!=prev.TARGET:
            raise ValueError('corpus')
    else:
        a['verified'] = verify_frontier.verify(image,corpus,x)
    r.s.write(output,image)
    a['verification'] = r.elapsed(t)
    t = r.clock()
    with closing(sqlite3.connect(database)) as db,db:
        key = a['full_store']['id']
        if not db.execute('SELECT 1 FROM run WHERE id=?',(key,)).fetchone():
            raise ValueError('missing run')
        details = json.dumps({k:a[k] for k in ['rows','index','deployment','verified']})
        db.execute('INSERT OR IGNORE INTO deployment VALUES (?,?,?)',
                   (key,r.digest(details.encode()),details))
    a['db_bytes'] = database.stat().st_size
    a['publication'] = r.elapsed(t)
    a['cpu'] = costs(a)
    check(a)
    return a


def recover_trace(database,key,path):
    # A new search can reconstruct the base trace without another teacher run.
    from contextlib import closing
    with closing(sqlite3.connect(f'file:{database}?mode=ro',uri=True)) as db:
        report = db.execute('SELECT report FROM run WHERE id=?',(key,)).fetchone()
        if not report:
            raise KeyError(key)
        a = json.loads(report[0])
        with tempfile.TemporaryFile() as tmp:
            for first,packed,digest in db.execute(
                    'SELECT first,content,digest FROM block WHERE run=? ORDER BY first',(key,)):
                chunk = zlib.decompress(packed)
                if r.digest(chunk)!=digest or tmp.tell()!=2*first:
                    raise ValueError('corrupt evidence')
                tmp.write(chunk[:len(chunk)//6])
            tmp.seek(0)
            out = tmp.read()
        if len(out)!=a['n']*2 or r.digest(out)!=a['trace']:
            raise ValueError('trace mismatch')
        with path.open('xb') as file:
            file.write(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    run = sub.add_parser('bench')
    for field in ['trace','archive','corpus','old','database']:
        run.add_argument(field,type=Path)
    run.add_argument('--jobs',type=int,default=1)
    run.add_argument('--output',type=Path,required=True)
    run.add_argument('--receipt',type=Path,required=True)
    for command in ['event','inherit','recover']:
        reader = sub.add_parser(command)
        reader.add_argument('database',type=Path)
        if command!='inherit':
            reader.add_argument('key')
        if command=='event':
            reader.add_argument('index',type=int)
        if command=='recover':
            reader.add_argument('output',type=Path)
    audit = sub.add_parser('check')
    audit.add_argument('--history',action='store_true')
    audit.add_argument('--receipt',type=Path,default=HERE/'round13.json')
    args = parser.parse_args()
    if args.command=='recover':
        return recover_trace(args.database,args.key,args.output)
    if args.command=='inherit':
        return print(json.dumps(inherit(args.database)))
    if args.command=='event':
        return print(json.dumps(event(args.database,args.key,args.index)))
    if args.command=='check':
        a = json.loads(args.receipt.read_text())
        check(a)
        print(prove(a,args.history))
    else:
        with tempfile.TemporaryDirectory() as folder:
            w = Path(folder)
            with args.trace.open('rb') as file:
                (w/'prefix').write_bytes(file.read(2*SAMPLE))
            prefix = evidence(w,w/'prefix',SAMPLE)
            print('Screen teacher',distill(w,prefix)['mask'],flush=True)
            record(w,args.database,SAMPLE)
            evidence(w,args.trace,N)
            record(w,args.database,N)
            bench(w,args.archive,args.corpus,args.old,args.jobs)
            a = finish(w,args.corpus,args.database,args.output)
            args.receipt.write_text(json.dumps(a,separators=(',',':'))+'\n')
    print(selected(a),a['cpu'])


if __name__=='__main__':
    main()
