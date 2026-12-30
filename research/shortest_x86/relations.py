"""Screen five causal predictions against the actual round 11 arithmetic coder."""
import json
from pathlib import Path
import subprocess
import argparse
import tempfile

import families as prev
from families import f,r,HERE,receipt,selected

BASE = selected(receipt(11))
N = f.N
SAMPLE = 262144
RECIPE = f.gradient_recipe(selected(receipt(9))['key'])
NAMES = ['control','edits','templates','permutation','exceptions','joint']


def trace(w,signals,n):
    start = r.clock()
    defs = [f'-D{k}={v}' for k,v in zip(f.EXPERT_MACROS,RECIPE)]
    if n==SAMPLE:
        subprocess.run(['g++','-O3','-ffp-contract=off',*defs,HERE/'relation_trace.cpp',
                        '-o','capture'],cwd=w,check=True)
    with signals.open('rb') as src, (w/str(n)).open('wb') as dst:
        subprocess.run(['./capture',str(n)],stdin=src,stdout=dst,cwd=w,check=True)
    data = (w/str(n)).read_bytes()
    if len(data)!=2*n:
        raise ValueError('bad trace length')
    meta = dict(sha256=r.digest(data),timing=r.elapsed(start))
    (w/f'trace{n}.json').write_text(json.dumps(meta))
    return meta


def code(w,n,mode,rate):
    start = r.clock()
    with (w/str(n)).open('rb') as src:
        subprocess.run(['./code',str(mode),str(rate),str(n)],cwd=w,stdin=src,check=True)
    main = (w/'main').read_bytes()
    return main,dict(mode=mode,rate=rate,main=len(main),digest=r.digest(main),timing=r.elapsed(start))


def screen(w):
    start = r.clock()
    subprocess.run(['g++','-O3',HERE/'relation_code.cpp','-o','code'],cwd=w,check=True)
    rows = [code(w,SAMPLE,0,0)[1]]
    for m in range(1,6):
        for rate in (8,11,14):
            rows.append(code(w,SAMPLE,m,rate)[1])
    result = dict(rows=rows,timing=r.elapsed(start))
    (w/'screen.json').write_text(json.dumps(result))
    return result


def finalists(rows):
    return [min((x for x in rows if x['mode']==m),key=lambda x:(x['main'],-x['rate']))
            for m in range(6)]


def full_trace(w,signals):
    import hashlib
    start = r.clock()
    with signals.open('rb') as file:
        if hashlib.file_digest(file,'sha256').hexdigest()!=f.SIGNALS:
            raise ValueError('uncertified teacher trace')
    verify = r.elapsed(start)
    data = trace(w,signals,N)
    data['verify'] = verify
    if not (w/str(N)).read_bytes().startswith((w/str(SAMPLE)).read_bytes()):
        raise ValueError('screen/full disagreement')
    (w/'full.json').write_text(json.dumps(data))
    return data


def adapter(mode,rate):
    if not mode:
        return None

    def apply(src):
        # The underlying Expert continues to learn on its own original probability.
        src = r.once(src,'struct ExpertView: Expert {', '''
#include "relation.h"
static Relation relation;
struct ExpertView: Expert {
    unsigned corrected;
    void learn(unsigned label){
        relation.learn(corrected,label,MODE);
        Expert::learn(label);
    }'''.replace('MODE',str(mode)))
        return r.once(src,'return Expert::forecast(f);',
                      f'return corrected=relation.forecast(Expert::forecast(f),{mode},{rate});')
    return apply


def load(w,name):
    return json.loads((w/(name+'.json')).read_text())


def build_all(w,archive,corpus,old):
    start = r.clock()
    target,blob,meta,build = prev.prepare(w,archive,corpus,old)
    prep = r.elapsed(start)
    rows = []
    for pick in finalists(load(w,'screen')['rows']):
        mode,rate = pick['mode'],pick['rate']
        main,stats = code(w,N,mode,rate)
        t = r.clock()
        if mode:
            blob,meta = build(stream=main,predictor=adapter(mode,rate))
        elif main!=f.split_incumbent(old.read_bytes(),prev.OLD,
                                    blob[-558950-4800:-558950])[1]:
            raise ValueError('baseline payload')
        row,image = prev.price(w,blob,meta,NAMES[mode],rate,compact=True)
        row.update(build_price=r.elapsed(t),recode=stats,main=len(main))
        if mode==0 and row['sha256']!=BASE['sha256']:
            raise ValueError('baseline image')
        if len(image)!=len(main)+5702+37783+18275+row['packed']+row['reader']:
            raise ValueError('component total')
        (w/f'candidate{mode}').write_bytes(image)
        rows.append(row)
        print(row['family'],len(main),len(image),flush=True)
    report = dict(rows=rows,prepare=prep,build=r.elapsed(start),
                  index=min(range(6),key=lambda i:rows[i]['total']))
    (w/'build.json').write_text(json.dumps(report))
    return report


DIGIT_SHA = 'a4190bb874ee30d3dea15e45913ae72f226a5773058a73b960b9c0aeaa3b4e28'


def digit_masks(w):
    digits = []
    for mask in f.d.seed_masks():
        raw = mask.to_bytes(8,'big').lstrip(b'\0')
        if 66 in raw:
            raise ValueError('mask delimiter')
        digits.extend([*raw,66])
    if len(f.d.seed_masks())!=32:
        raise ValueError('mask count')
    f.configure_prefix(w,prev.WIDTH)
    path = w/'0/masks.inc'
    params = path.read_text().split('\n',1)[1]
    path.write_text('#define DIGIT_MASKS\nstatic Z masks[32];\n'
                    'static const B digits[] __attribute__((aligned(1)))={'+
                    ','.join(map(str,digits))+'};\n'+params)


def repack(w,archive,corpus,old):
    start = r.clock()
    data = load(w,'build')
    _,_,_,build = prev.prepare(w,archive,corpus,old)
    digit_masks(w)
    # Reuse each already verified arithmetic payload. Only change the outer reader.
    for i,row in enumerate(data['rows'][:6]):
        t = r.clock()
        prior = (w/f'candidate{i}').read_bytes()
        if r.digest(prior)!=row['sha256']:
            raise ValueError('wrapper digest')
        tail = row['main']+5702+18275
        main = prior[-tail:-5702-18275]
        if r.digest(main)!=row['recode']['digest']:
            raise ValueError('main stream digest')
        blob,meta = build(stream=main,predictor=adapter(i,row['key']))
        if meta['inner']!=row['inner']:
            raise ValueError('inner changed')
        image,price = r.rec.wrap(w/'0',blob,tail+37783,3,r.normalize,
                                 mixed=True,extra=4800,custom_masks=True)
        if image[price['bootstrap']:]!=prior[row['reader']:]:
            raise ValueError('payload changed')
        if not i and r.digest(image)!=DIGIT_SHA:
            raise ValueError('compact control mismatch')
        (w/f'candidate{i+6}').write_bytes(image)
        item = dict(row,reader=price['bootstrap'],total=len(image),sha256=r.digest(image),
                    timing=price['timing'],build_price=r.elapsed(t))
        data['rows'].append(item)
        print('digits',item['family'],item['total'],flush=True)
    data['index'] = min(range(12),key=lambda j:data['rows'][j]['total'])
    data['repack'] = r.elapsed(start)
    (w/'both.json').write_text(json.dumps(data))
    return data


def validate(a):
    grid = [(0,0)] + [(m,t) for m in range(1,6) for t in (8,11,14)]
    samples = a['sample']['rows']
    if [(x['mode'],x['rate']) for x in samples]!=grid:
        raise ValueError('screen coverage')
    if a['teacher']!=f.SIGNALS or a['decisions']!=N or a['sample_bits']!=SAMPLE:
        raise ValueError('wrong input')
    rows = a['rows']
    if len(rows)!=12 or rows[0]['sha256']!=BASE['sha256'] or rows[0]['total']!=BASE['total']:
        raise ValueError('round 11 mismatch')
    for row,pick in zip(rows,finalists(samples)*2):
        stats = row['recode']
        if (row['family'],row['key'],row['main'])!=(NAMES[pick['mode']],pick['rate'],stats['main']):
            raise ValueError('wrong screen survivor')
        if (stats['mode'],stats['rate'])!=(pick['mode'],pick['rate']):
            raise ValueError('wrong recoder')
        if (row['pic']!=18275 or row['total']!=5702+37783+18275+row['main']+
                row['packed']+row['reader']):
            raise ValueError('bad accounting')
        for value in (row['sha256'],row['inner'],stats['digest']):
            if len(bytes.fromhex(value))!=32:
                raise ValueError('bad digest')
    if rows[6]['sha256']!=DIGIT_SHA or rows[6]['total']!=573498:
        raise ValueError('digit control')
    for x,y in zip(rows,rows[6:]):
        if any(x[k]!=y[k] for k in ('inner','main','packed','recode')):
            raise ValueError('inner stream changed')
    if a['index']!=min(range(12),key=lambda i:rows[i]['total']):
        raise ValueError('wrong selected row')


def certificate(a,history=False):
    validate(a)
    rows = a['rows']
    entries = ',\n'.join(
        f"⟨{i},{x['main']},37783,18275,{x['packed']},{x['reader']},{x['total']}⟩"
        for i,x in enumerate(rows))
    source = prev.certificate(receipt(11)) if history else (HERE/'Frontier.lean').read_text()
    source += '\n'+(HERE/'Relations.lean').read_text().removeprefix('import Std')
    for pick in finalists(a['sample']['rows'])[1:]:
        options = [(x['main'],x['rate']) for x in a['sample']['rows'] if x['mode']==pick['mode']]
        source += f"""
example : (({pick['main']},{pick['rate']}) ∈ ({options} : List (Nat × Nat))) ∧
    ({options} : List (Nat × Nat)).all (fun x => decide
      ({pick['main']} < x.1 ∨ ({pick['main']} = x.1 ∧ x.2 ≤ {pick['rate']}))) = true := by decide
"""
    n = selected(a)['total']
    source += f"""
def rows12 : List Frontier.Row := [{entries}]
theorem check12 : Frontier.check rows12 12 {a['index']} {n} 573566 = true := by decide
theorem measured12 : Frontier.Minimum (Frontier.admissible 12 rows12) {n} :=
  (Frontier.minimum rows12 12 {a['index']} {n} 573566 check12).2
theorem extend12 {{A : Type}} {{prior : A → Nat → Prop}}
    (previous : Frontier.Minimum prior 573566) :
    Frontier.Minimum (Frontier.union prior (Frontier.admissible 12 rows12)) {n} :=
  Frontier.expand previous check12
"""
    if history:
        source += f"""
def cost12 := Frontier.union cost11 (Frontier.admissible 12 rows12)
theorem min12 : Frontier.Minimum cost12 {n} := extend12 min11
"""
    return source


def prove(a,history=False):
    start = r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],
                   input=certificate(a,history),text=True,check=True)
    return r.elapsed(start)


def costs(a):
    parts = dict(screen=a['prefix']['timing']['cpu_s']+a['sample']['timing']['cpu_s'],
                 trace=a['trace']['verify']['cpu_s']+a['trace']['timing']['cpu_s'],
                 full=a['build']['cpu_s']+a['repack']['cpu_s'],proof=a['proof']['cpu_s'],
                 verification=a['verification']['cpu_s'])
    return {k:round(v,6) for k,v in dict(**parts,total=sum(parts.values())).items()}


def check(a):
    validate(a)
    v = a['verified']
    if (v['image_sha256']!=selected(a)['sha256'] or v['output_sha256']!=prev.TARGET or
            v['output_bytes']!=3141622 or v['members']!=receipt(11)['members']):
        raise ValueError('verification mismatch')
    if a['cpu']!=costs(a):
        raise ValueError('CPU mismatch')


def finish(w,corpus,output):
    import verify_frontier
    a = load(w,'both')
    a.update(teacher=f.SIGNALS,decisions=N,sample_bits=SAMPLE,prefix=load(w,'trace'+str(SAMPLE)),
             sample=load(w,'screen'),trace=load(w,'full'))
    a['proof'] = prove(a)
    start = r.clock()
    winner = selected(a)
    image = (w/f"candidate{a['index']}").read_bytes()
    if r.digest(image)!=winner['sha256'] or len(image)!=winner['total']:
        raise ValueError('file mismatch')
    reuse = winner['sha256'] in (BASE['sha256'],DIGIT_SHA)
    if reuse:
        previous = receipt(11)
        prev.check(previous)
        pos = 0
        for entry in previous['members']:
            b = (corpus/entry['name']).read_bytes()
            if pos!=entry['offset'] or len(b)!=entry['size'] or r.digest(b)!=entry['sha256']:
                raise ValueError('manifest mismatch')
            pos += len(b)
        if pos!=3141622:
            raise ValueError('length mismatch')
        recorded = previous['replays'][0]
        if winner['sha256']==DIGIT_SHA:
            saved = load(HERE,'digit_replay')
            cost = saved['replay']
            if saved['winner']!=DIGIT_SHA or saved['path']['parent']!=winner['inner']:
                raise ValueError('wrong prior replay')
            recorded = dict(sha256=saved['winner'],output_sha256=saved['output_sha256'],
                            output_bytes=saved['output_bytes'],
                            replay=dict(cpu_s=round(cost['user']+cost['system'],6),
                                        wall_s=cost['wall'],peak_process_KiB=cost['maxrss_KiB']))
        v = dict(image_sha256=recorded['sha256'],output_sha256=recorded['output_sha256'],
                 output_bytes=recorded['output_bytes'],members=previous['members'],
                 timing=recorded['replay'])
    else:
        v = verify_frontier.verify(image,corpus,winner)
    a.update(verified=v,reused_replay=reuse)
    r.s.write(output,image)
    a['verification'] = r.elapsed(start)
    a['cpu'] = costs(a)
    check(a)
    return a


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    run = sub.add_parser('bench')
    for name in ('archive','calgary','round10','signals'):
        run.add_argument(name,type=Path)
    run.add_argument('--receipt',type=Path,required=True)
    run.add_argument('--output',type=Path,required=True)
    audit = sub.add_parser('check')
    audit.add_argument('--receipt',type=Path,default=HERE/'round12.json')
    audit.add_argument('--history',action='store_true')
    args = parser.parse_args()
    if args.command=='bench':
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            trace(w,args.signals,SAMPLE)
            print('Screen survivors',finalists(screen(w)['rows']),flush=True)
            full_trace(w,args.signals)
            build_all(w,args.archive,args.calgary,args.round10)
            repack(w,args.archive,args.calgary,args.round10)
            a = finish(w,args.calgary,args.output)
            args.receipt.write_text(json.dumps(a,separators=(',',':'))+'\n')
    else:
        a = json.loads(args.receipt.read_text())
        check(a)
        prove(a,args.history)
    print(selected(a),a['cpu'])


if __name__=='__main__':
    main()
