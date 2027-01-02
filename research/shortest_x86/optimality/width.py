"""Full Calgary counterfactuals for the width-64 reuse mask 3 reader."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp

HERE = Path(__file__).resolve().parent
X = HERE.parent
PLANS = ['64','65','68','72','80','96','128','r65','r72','r80','r96','r112','r128','r160','r192','r256']


def split_header(src, recurrent, vocabulary, retrieval):
    """Take independent prefixes of the same recurrent state."""
    if (src.count('#define WIDTH 64') != 1 or
            not 1 <= vocabulary <= recurrent <= 256 or
            not 1 <= retrieval <= recurrent):
        raise ValueError((recurrent, vocabulary, retrieval))
    src = src.replace('#define WIDTH 64', f'#define WIDTH {recurrent}')
    if vocabulary == retrieval == recurrent:
        return src
    start = src.index('struct Point')
    middle = src.index('struct Lexeme', start)
    end = src.index('void consult(', middle)
    query, words = src[start:middle], src[middle:end]
    helper = ''
    if retrieval != recurrent:
        query = query.replace('WIDTH', str(retrieval))
        query = query.replace('inner(state,state)', f'norm{retrieval}(state)')
        helper = '''static float norm64(const Vector &v){
    float x=0;
    for(int i=0;i<64;i++)x+=v.v[i]*v.v[i];
    return x;
}
'''.replace('64', str(retrieval))
    if vocabulary != recurrent:
        words = words.replace('WIDTH', str(vocabulary)).replace('Vector', 'LexVector')
        words = words.replace('inner(w.weights,thought)', f'dot{vocabulary}(w.weights,thought)')
        words = words.replace('adjust(w.weights,grad,thought', f'adjust{vocabulary}(w.weights,grad,thought')
        helper += '''struct LexVector {float v[64];};
static float dot64(const LexVector &a,const LexVector &b){
    float x=0;
    for(int i=0;i<64;i++)x+=a.v[i]*b.v[i];
    return x;
}
static void adjust64(LexVector &w,LexVector &grad,const LexVector &h,float error,float rate){
    for(int i=0;i<64;i++){
        grad.v[i]+=w.v[i]*error;
        w.v[i]+=rate*error*h.v[i];
    }
}
'''.replace('64', str(vocabulary))
    return src[:start]+helper+query+words+src[end:]


def header(src, plan):
    if plan not in PLANS:
        raise ValueError(plan)
    recurrent = int(plan.lstrip('r'))
    aux = 64 if plan.startswith('r') else recurrent
    return split_header(src, recurrent, aux, aux)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


SCALE = 1 << 24
EVENTS = 18014432
CONTROL = '8d4f61e8584abcff91805bdccd0ca3a2d6134ca11a56fc24a85aab2a703c32e8'
SIGNALS = 'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'
PACKET = '33e2e8d47755ba14d526b43ff0c447fdaf281af345e04580bcb0dd1a36e9cbe9'


def q24(n):
    """Floor of 2^24 log2(65536/n) by outward-rounded binary squaring."""
    if not 0 < n <= 65536:
        raise ValueError(n)
    one = 1 << 96
    v = 0
    while n*2 <= 65536:
        n *= 2
        v += 1
    lo = (65536*one)//n
    hi = (65536*one+n-1)//n
    for _ in range(24):
        lo,hi = lo*lo//one, (hi*hi+one-1)//one
        v *= 2
        if lo >= 2*one:
            v += 1
            lo,hi = lo//2,(hi+1)//2
        elif hi >= 2*one:
            raise ArithmeticError('ambiguous log bit')
    return v


def compile_tools(root, base):
    import struct
    (root/'q24').write_bytes(struct.pack('<32768I',*(q24(2*i+1) for i in range(32768))))
    for src,name in [(X/'precision/trace.cpp','trace'),(X/'head_search/long20.cpp','filter'),
                     (HERE/'width_loss.cpp','loss')]:
        sp.run(['g++','-std=c++17','-O3','-I',base,'-I',X,src,'-o',root/name],check=True)


def recode(root, work):
    with (work/'forecast').open('rb') as raw, (work/'corrected').open('wb') as out:
        sp.run([root/'filter'],stdin=raw,stdout=out,check=True)
    with (work/'corrected').open('rb') as f:
        counts=json.loads(sp.check_output([root/'trace','0','8'],cwd=work,stdin=f))
    if sum(g['coded'] for g in counts)!=EVENTS:
        raise ValueError('coded count')
    with (work/'corrected').open('rb') as f:
        fields=list(map(int,sp.check_output([root/'loss',root/'q24',root/'64/corrected'],stdin=f).split()))
    if len(fields)!=16:
        raise ValueError('loss report')
    return dict(files=fields[:12],better=fields[12],worse=fields[13],
                gain=fields[14],harm=fields[15])


def measure(root, work, packet):
    from ..match_champion.bench import price
    details=recode(root,work)
    elf,row=price(work,packet,(work/'adaptive_expert.h').read_text())
    if work.name=='64' and row['sha']!=CONTROL:
        raise ValueError('width 64 control drift')
    bss=int(sp.check_output(['size',work/'image']).splitlines()[1].split()[2])
    row.update(details,plan=work.name,bss=bss,forecast=digest(work/'forecast'),
               stream=digest(work/'main'))
    (work/'elf.run').write_bytes(elf)
    (work/'price.json').write_text(json.dumps(row)+'\n')
    return row


def champion():
    """Apply the two reuse edits before changing any dimensions."""
    from ..shared_prediction.model import once, variant
    src,trie=variant(43)
    src=once(src,'bitNode, ','').replace('    bitNode=node;','').replace('bitNode','ppm.prefix')
    src=once(src,'consult(U node,U file)','consult(U node,U file,float baseline)')
    src=once(src,'float baseline=features[0]+features[16]*.5f;','')
    src=once(src,'{float z=features[0]+(1.0f)*features[16];features[17]=(__builtin_fabsf(z)*features[15])*.25f;}',
             'float baseline=features[0]+features[16];features[17]=(__builtin_fabsf(baseline)*features[15])*.25f;')
    src=once(src,'consult(prefix,file);','consult(prefix,file,baseline);')
    from .recurrent import PINS
    if hashlib.sha256(src.encode()).hexdigest()!=PINS['adaptive_expert.h']:
        raise ValueError('mask 3 header drift')
    return src,trie


def benchmark(root,seed,signals,jobs, *, plans=PLANS, build=header):
    from concurrent.futures import ThreadPoolExecutor
    from ..shared_prediction import bench as shared
    if jobs<1 or digest(seed)!=shared.SEED or digest(signals)!=SIGNALS:
        raise ValueError('check jobs, seed and expanded SIGNALS')
    root.mkdir(mode=0o700)
    tail=shared.r.handoff(seed.read_bytes())[-558116:]
    if hashlib.sha256(tail).hexdigest()!=PACKET:
        raise ValueError('seed packet')
    packet=tail[:42267]+bytes(493002)+tail[-22826:]
    (root/'side').write_bytes(tail[-22826:-18253])
    composition=shared.configure(root,shared.prior.read('descent')['winner'],
                                 shared.prior.read('pool')['params'],64)
    (root/'composition.h').write_text(composition)
    (root/'reader').write_text(shared.edit((root/'reader').read_text(),1))
    src,trie=champion()
    compile_tools(root,root)

    def one(plan):
        work=root/plan
        work.mkdir()
        for name in ('reader','image.ld','side','composition.h','learned.inc','fork.h'):
            shutil.copyfile(root/name,work/name)
        (work/'adaptive_expert.h').write_text(build(src,plan))
        (work/'backoff.h').write_text(trie)
        sp.run(['g++','-O3','-ffp-contract=off','-I',work,X/'suffix/probe.cpp',
                '-o',work/'probe'],check=True)
        with (work/'forecast').open('wb') as f:
            sp.run([work/'probe',signals,'18022496'],stdout=f,check=True)
        return measure(root,work,packet)

    rows=[one('64')]
    with ThreadPoolExecutor(jobs) as pool:
        rows.extend(pool.map(one,plans[1:]))
    (root/'width.json').write_text(json.dumps(rows,indent=2)+'\n')
    winner=min(rows,key=lambda r:r['total'])
    elf=(root/winner['plan']/'elf.run').read_bytes()
    if hashlib.sha256(elf).hexdigest()!=winner['sha']:
        raise ValueError('winner changed')
    print('Recovered',shared.verify(elf))
    return rows


def validate(rows, plans=PLANS):
    if [r['plan'] for r in rows]!=plans or rows[0]['sha']!=CONTROL:
        raise ValueError('missing or reordered plan')
    ref=rows[0]
    if (ref['main'],ref['packed'],ref['total'])!=(492914,14790,569073):
        raise ValueError('control price')
    for row in rows:
        if (len(row['files'])!=12 or min(row['files'])<0 or
            min(row[k] for k in ('main','packed','gain','harm','better','worse'))<0 or
            row['better']+row['worse']>EVENTS or
            row['total']!=61369+row['main']+row['packed'] or
            sum(ref['files'])-sum(row['files'])!=row['gain']-row['harm']):
            raise ValueError(row['plan'])


def render(rows):
    validate(rows)
    ref=rows[0]
    winner=min(rows,key=lambda r:r['total'])
    prices=[r['total'] for r in rows]
    lean=['import Init','','namespace MinArc.WidthGrid','']
    doc=['# Full Calgary width sweep','',
         f"Minimum complete size is {winner['total']:,} bytes at {winner['plan']}.",
         f"That saves {ref['total']-winner['total']:,} bytes against width 64.",'',

         '| Plan | Ideal Δ bytes | Stream | Packed | Complete | Δ complete |',
         '|---|---:|---:|---:|---:|---:|']
    for row in rows:
        name=row['plan']
        a,b,c=row['main'],row['packed'],row['total']
        q=sum(row['files'])
        delta=q-sum(ref['files'])
        doc.append(f"| {name} | {delta/(8*SCALE):+.2f} | {a} | {b} | {c} | {c-ref['total']:+} |")
        lean.extend([f'theorem plan_{name} :',
                     f'    {a} + {b} + 61369 = {c} ∧',
                     f"    {q} + {row['gain']} = {sum(ref['files'])} + {row['harm']} ∧",
                     f"    {row['better']} + {row['worse']} ≤ {EVENTS} := by decide",''])
    scores=[sum(r['files']) for r in rows]
    lower=min(scores)
    oracle=sum(min(col) for col in zip(*(r['files'] for r in rows),strict=True))
    others=sorted(scores)[1:]
    if lower+EVENTS < min(others):
        lean.extend(['theorem roundingSeparated :',
                     f'    ∀ n ∈ ({others} : List Nat), {lower} + {EVENTS} < n := by decide',''])
    lean.extend(['theorem bestScore :',
                 f'    {lower} ∈ ({scores} : List Nat) ∧',
                 f'    (∀ n ∈ ({scores} : List Nat), {lower} ≤ n) := by decide','',
                 'theorem minimum :',
                 f"    {winner['total']} ∈ ({prices} : List Nat) ∧",
                 f"    (∀ n ∈ ({prices} : List Nat), {winner['total']} ≤ n) := by decide",
                 '', 'end MinArc.WidthGrid'])
    doc.extend(['','Negative deltas favor the candidate. Each ideal difference has less than',
                '0.135 byte of Q24 uncertainty before display rounding. Packed includes',
                '4,800 geo bytes. The remaining fixed contribution is 61,369 bytes.',
                'An r prefix keeps retrieval and lexical dimensions at 64.','',
                '## Ideal changes by file in joint stream order'])
    from .report import ORDER
    for group in (rows[1:7],rows[7:]):
        doc.extend(['','| File | '+' | '.join(r['plan'] for r in group)+' |',
                    '|---|'+'---:|'*len(group)])
        for i,name in enumerate(ORDER[:12]):
            values=[(r['files'][i]-ref['files'][i])/(8*SCALE) for r in group]
            doc.append('| '+name+' | '+' | '.join(f'{x:+.2f}' for x in values)+' |')
    doc.extend(['','Geo and pic retain their existing separate streams. Individual deltas',
                'include history from earlier files and cannot be selected independently.'])
    doc.extend(['','## Predictive information and overhead','',
                f'Best single-plan ideal saving versus 64 is {(scores[0]-lower)/(8*SCALE):.2f} bytes.',
                f'Free per-file selection on frozen predictions would save {(scores[0]-oracle)/(8*SCALE):.2f} ideal bytes.',
                'That hindsight figure omits routing, shared state and implementation costs.','',
                '| Plan | Better events | Worse events | Gain bytes | Harm bytes | Packed Δ | BSS Δ bytes |',
                '|---|---:|---:|---:|---:|---:|---:|'])
    for r in rows[1:]:
        doc.append(f"| {r['plan']} | {r['better']} | {r['worse']} | {r['gain']/(8*SCALE):.2f} | "
                   f"{r['harm']/(8*SCALE):.2f} | {r['packed']-ref['packed']:+} | {r['bss']-ref['bss']:+} |")
    return {'WidthGrid.lean':'\n'.join(lean)+'\n','width.md':'\n'.join(doc)+'\n'}


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replay',nargs=3,type=Path,metavar=('WORK','SEED','SIGNALS'))
    p.add_argument('--jobs',type=int,default=1)
    args=p.parse_args(argv)
    rows=json.loads((HERE/'width.json').read_text())
    for name,text in render(rows).items():
        if (HERE/name).read_text()!=text:
            raise ValueError('stale '+name)
    if args.replay and benchmark(*(x.resolve() for x in args.replay),args.jobs)!=rows:
        raise ValueError('width ledger mismatch')
    print((HERE/'width.md').read_text())
