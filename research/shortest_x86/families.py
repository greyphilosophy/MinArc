"""Round 11. Reprice executable transforms starting from round 10."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import frontier as f
from frontier import r, d, c, HERE, selected, receipt, EXTRA

OLD = selected(receipt(10))
WIDTH = selected(receipt(8))['key']
TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def spaces():
    # Each row space induces a partition. Use the cheapest parity basis
    # (total XOR gates without sharing, then lexicographic order).
    bases = {}
    multiplicity = Counter()
    for a,b,e in combinations(range(1,32),3):
        if a ^ b == e:
            continue
        span = tuple(sorted((a,b,e,a^b,b^e,e^a,a^b^e)))
        multiplicity[span] += 6
        candidate = (sum(x.bit_count()-1 for x in (a,b,e)), (a,b,e))
        bases[span] = min(candidate, bases.get(span,candidate))
    if len(bases)!=155 or set(multiplicity.values())!={168}:
        raise ValueError('incomplete basis enumeration')
    return sorted(row for cost,row in bases.values())


def projections():
    for basis in spaces():
        yield 'linear', basis, [sum(((x&m).bit_count()%2)<<i
                                    for i,m in enumerate(basis)) for x in range(32)]
    for name,op in [('and',lambda a,b,c:a&b), ('or',lambda a,b,c:a|b),
                    ('cubic',lambda a,b,c:a&b&c)]:
        yield 'boolean', name, [(x&7)^op(x>>3&1,x>>4,x>>1&1) for x in range(32)]


def projection(table):
    # Five consecutive errors under a previous-byte predictor.
    return ('static const B proj[]={' + ','.join(map(str,table)) + '};\n'
            '#define FOURTH(h) ((((h)>>16)&31)+32*proj[((h)^((h)>>8))&31])\n')


def prepare(w,archive,corpus,incumbent):
    target = dict(r.cases(corpus))['calgary-solid']
    if r.digest(target)!=TARGET:
        raise ValueError('wrong Calgary corpus')
    src,data = r.rec.unpack(archive,w)
    defs = f.numeric(w, selected(receipt(6))['key'])
    g,_ = d.stream(w,(corpus/'geo').read_bytes(),c.setting(7),defs)
    geo,main,pic = f.split_incumbent(incumbent.read_bytes(),OLD,g[:EXTRA])
    if g!=geo:
        raise ValueError('geo mismatch')
    (w/'side.bin').write_bytes(data[-5702:])
    patch = selected(receipt(4))['key']
    mod = f.patch_adapter(f.signal_reader(f.gradient_recipe(selected(receipt(9))['key'])),patch)

    def build(picture=pic, undo='', patch_key=patch, *, stream=main, predictor=None):
        def adapt(code):
            out = mod(code)
            if undo:
                call = 'raster::run(output+dst,513216,216,bbStart+5702+0);'
                out = r.once(out,call,call+undo)
            return predictor(out) if predictor else out
        return f.build(w,src,stream,adapt,pic=picture,spatial=f.patch_view(patch_key),
                       geo=geo,geo_defs=defs,flags=OLD['flags'])
    blob,meta = build()
    if meta['inner']!=OLD['inner']:
        raise ValueError('round 10 changed')
    return target,blob,meta,build


def price(w,blob,meta,family,key,hook='',headers=None,width=32,compact=False):
    start = r.clock()
    f.configure_prefix(w,[width,*WIDTH[1:]])
    if compact:
        path = w/'0/masks.inc'
        path.write_text(path.read_text().replace('masks[]=', 'masks[] __attribute__((aligned(8)))='))
    with (w/'0/masks.inc').open('a') as file:
        file.write(hook)
    n = meta['main']+meta['geo']+meta['pic']+5702
    # Supply changed headers to the encoder only. CHECK compares against
    # the original inner ELF, including every unmodified payload byte.
    image,price = r.rec.wrap(w/'0',blob,n,3,r.normalize,mixed=True,extra=EXTRA,
                             custom_masks=True, encode_extra=headers)
    row = dict(family=family,key=key,width=width,packed=price['compressed'],
               reader=price['bootstrap'],pic=meta['pic'],total=len(image),
               inner=meta['inner'],sha256=r.digest(image),timing=r.elapsed(start))
    return row,image


def probe(task):
    root,blob,meta,item = task
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        w = Path(tmp)
        (w/'0').mkdir()
        shutil.copy(root/'0/packet.S',w/'0')
        row,image = price(w,blob,meta,*item)
        (root/row['sha256']).write_bytes(image)
        return row


def first(w,archive,corpus,incumbent,jobs):
    from concurrent.futures import ProcessPoolExecutor
    t = r.clock()
    target,blob,meta,_ = prepare(w,archive,corpus,incumbent)
    prep = r.elapsed(t)
    t = r.clock()
    items = [('control',width,'',None,width) for width in range(32,23,-1)]
    items += [(family,key,projection(table)) for family,key,table in projections()]
    with ProcessPoolExecutor(jobs) as pool:
        rows = list(pool.map(probe,[(w,blob,meta,x) for x in items]))
    if rows[0]['sha256']!=OLD['sha256']:
        raise ValueError('control')
    report = dict(prepare=prep,projection_search=r.elapsed(t),jobs=jobs,rows=rows)
    (w/'first.json').write_text(json.dumps(report))
    return report


def lift(raw,stride):
    if len(raw)%(2*stride):
        raise ValueError('unpaired sample')
    out = bytearray(raw)
    for i,a in enumerate(raw):
        if i//stride%2==0:
            delta = (raw[i+stride]-a)&255
            out[i],out[i+stride] = (a+(delta>>1))&255,delta
    return bytes(out)


def unlift(size,stride):
    return f'''for(unsigned j=0;j<{size};j+={2*stride})
    for(unsigned i=j;i<j+{stride};i++){{
        p[i]-=p[i+{stride}]>>1;
        p[i+{stride}]+=p[i];
    }}'''


def rank(raw,lag):
    # Swap the causal prediction with rank zero, preserving all other labels.
    out = bytearray(raw)
    for i in range(lag,len(raw)):
        x,p = raw[i],raw[i-lag]
        out[i] = 0 if x==p else p if x==0 else x
    return bytes(out),f'''for(U i={lag};i<FILTER_HEADERS;i++){{
        B a=p[i-{lag}];
        p[i]=p[i]==a?0:p[i]?p[i]:a;
    }}'''


def lyndon(s):
    i = 0
    while i<len(s):
        j,k = i+1,i
        while j<len(s) and s[k]<=s[j]:
            k = i if s[k]<s[j] else k+1
            j += 1
        while i<=k:
            yield s[i:i+j-k]
            i += j-k


def reorder(raw,bijective):
    from functools import cmp_to_key
    if bijective:
        words = [w[i:]+w[:i] for w in lyndon(raw) for i in range(len(w))]
        words.sort(key=cmp_to_key(lambda a,b:(a+b>b+a)-(a+b<b+a)))
        last = bytes(w[-1] for w in words)
        loop = '''for(U i=0;i<n;i++){
            U j=i;
            while(lf[j]!=n){
                p[--end]=last[j];
                U k=lf[j]; lf[j]=n; j=k;
            }
        }'''
    else:
        order = sorted(range(len(raw)),key=lambda i:raw[i:]+raw[:i])
        last = bytes(raw[i-1] for i in order)
        loop = f'U j={order.index(0)}; while(end){{p[--end]=last[j];j=lf[j];}}'
    return last,'''enum {n=FILTER_HEADERS};
        static U counts[257],lf[n];
        static B last[n];
        for(U i=0;i<n;i++)counts[(last[i]=p[i])+1]++;
        for(U i=1;i<=256;i++)counts[i]+=counts[i-1];
        for(U i=0;i<n;i++)lf[i]=counts[last[i]]++;
        U end=n;
    '''+loop


def header_tests(raw):
    for stride in (1,4):
        yield 'lifting',f'geo-{stride}',lift(raw,stride),unlift(EXTRA,stride)
    for lag in (1,4,192):
        data,undo = rank(raw,lag)
        yield 'rank',lag,data,undo
    for bijective in (False,True):
        data,undo = reorder(raw,bijective)
        yield 'sorting','lyndon' if bijective else 'bwt',data,undo


def second(w,archive,corpus,incumbent,deep=False):
    start = r.clock()
    target,blob,meta,build = prepare(w,archive,corpus,incumbent)
    rows = []
    n = OLD['total']-OLD['price']['bootstrap']-OLD['price']['compressed']
    raw = blob[-n-EXTRA:-n]
    for family,key,data,undo in header_tests(raw):
        hook = f'#define UNDO_HEADER\n#define FILTER_HEADERS {EXTRA}\nstatic void undo_header(B *p){{{undo}}}\n'
        row,image = price(w,blob,meta,family,key,hook,data)
        (w/row['sha256']).write_bytes(image)
        rows.append(row)
        print(key,row['total'],flush=True)
    pic = (corpus/'pic').read_bytes()
    patch = list(selected(receipt(4))['key'])
    # Lifting changes the sparsity of the page and the number of patch lookups.
    if not deep:
        patch[1] = 16
    for stride in (1,216):
        t = r.clock()
        lifted = lift(pic,stride)
        packet,_ = d.stream(w,lifted,'multi',f.patch_view(patch))
        inner,info = build(packet,'{auto p=output+dst;'+unlift(len(pic),stride)+'}',patch)
        setup = r.elapsed(t)
        row,image = price(w,inner,info,'lifting',('pic-' if deep else 'pic16-')+str(stride))
        row['encode_build'] = setup
        rows.append(row)
        (w/row['sha256']).write_bytes(image)
        print(row['key'],row['total'],flush=True)
    report = dict(header_picture_search=r.elapsed(start),rows=rows)
    (w/'second.json').write_text(json.dumps(report))
    return report


def inline_menu():
    for width in (32,31):
        for name,expr in [('control','h>>16'),('and','(h>>16)&(h>>8)'),
                          ('or','(h>>16)|h'),('quadratic','(h>>16)^(h&(h>>8))'),
                          ('cubic','(h>>16)^(h&(h>>8)&(h>>24))'),
                          ('low3','((h>>16)&248)|((h^(h>>8))&7)')]:
            yield ('aligned' if name=='control' else 'inline',name,
                   f'#define FOURTH(h) (({expr})&255)\n',None,width,True)


def compact(w,jobs):
    from concurrent.futures import ProcessPoolExecutor
    start = r.clock()
    blob = (w/'0/image').read_bytes()
    if r.digest(blob)!=OLD['inner']:
        raise ValueError('changed inner')
    with ProcessPoolExecutor(jobs) as pool:
        rows = list(pool.map(probe,[(w,blob,OLD,x) for x in inline_menu()]))
    report = dict(compact_search=r.elapsed(start),rows=rows)
    (w/'compact.json').write_text(json.dumps(report))
    return report


def replay(w,row,target):
    image = (w/row['sha256']).read_bytes()
    if r.digest(image)!=row['sha256'] or len(image)!=row['total']:
        raise ValueError('image mismatch')
    result = dict(sha256=row['sha256'])
    with tempfile.TemporaryDirectory() as tmp:
        start = r.clock()
        r.s.write(Path(tmp)/'recover',image)
        out = subprocess.check_output(['./recover'],cwd=tmp,env={},stdin=subprocess.DEVNULL,
                                      timeout=7200)
        if out!=target:
            raise ValueError('Calgary mismatch')
        result.update(output_sha256=r.digest(out),output_bytes=len(out),replay=r.elapsed(start))
    return result


def menu():
    for width in range(32,23,-1):
        yield 'control',width,width
    for name,key,_ in projections():
        yield name,list(key) if name=='linear' else key,32
    for name,key,_,_,width,_ in inline_menu():
        yield name,key,width
    for name,keys in [('lifting',['geo-1','geo-4']),('rank',[1,4,192]),
                      ('sorting',['bwt','lyndon']),('lifting',['pic16-1','pic16-216','pic-1','pic-216'])]:
        for key in keys:
            yield name,key,32


def validate(data):
    rows = data['rows']
    if [(x['family'],x['key'],x['width']) for x in rows]!=list(menu()):
        raise ValueError('wrong or incomplete menu')
    if rows[0]['sha256']!=OLD['sha256'] or rows[0]['total']!=OLD['total']:
        raise ValueError('control mismatch')
    for i,row in enumerate(rows):
        if i<len(rows)-4 and (row['inner']!=OLD['inner'] or row['pic']!=OLD['pic']):
            raise ValueError('unexpected inner')
        terms = [row[k] for k in ('reader','packed','pic')]
        if any(type(x)!=int or x<=0 for x in terms) or sum(terms)+497190+37783+5702!=row['total']:
            raise ValueError('accounting')
        for key in ('sha256','inner'):
            if len(bytes.fromhex(row[key]))!=32:
                raise ValueError('malformed digest')
    if data['index']!=min(range(len(rows)),key=lambda i:rows[i]['total']):
        raise ValueError('wrong winner')


def certificate(data):
    validate(data)
    rows = data['rows']
    m = rows[data['index']]['total']
    prior = receipt(10)
    f.validate_replay(prior)
    history = f.certificate(prior)
    model = (HERE/'Families.lean').read_text().removeprefix('import Std')
    entries = ',\n'.join(
        f"⟨{i},497190,37783,{a['pic']},{a['packed']},{a['reader']},{a['total']}⟩"
        for i,a in enumerate(rows))
    return history+'\n'+model+f"""
set_option maxRecDepth 8192
set_option maxHeartbeats 4000000
def rows11 : List Frontier.Row := [{entries}]
theorem check11 : Frontier.check rows11 190 {data['index']} {m} 573614 = true := by decide
def cost11 := Frontier.union cost10 (Frontier.admissible 190 rows11)
theorem min11 : Frontier.Minimum cost11 {m} := Frontier.expand min10 check11
theorem outside11 : ¬ ∃ a, cost10 a {m} :=
  Comparison.outside cost10 _ {m} min10.2.2 (by decide)
"""


def prove(data):
    start = r.clock()
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],
                   text=True,input=certificate(data),check=True)
    return r.elapsed(start)


def assemble(grid,more,deep):
    data = {}
    rows = []
    for p in [grid/'first.json',grid/'compact.json',more/'second.json']:
        part = json.loads(p.read_text())
        rows.extend(part.pop('rows'))
        data.update(part)
    # The two independent picture passes repeat the header trials.
    # Charge both runs and require identical files for the repeated rows.
    extra = json.loads((deep/'second.json').read_text())
    if [x['sha256'] for x in rows[-9:-2]]!=[x['sha256'] for x in extra['rows'][:-2]]:
        raise ValueError('repeated header trials disagree')
    data['deep_search'] = extra['header_picture_search']
    rows.extend(extra['rows'][-2:])
    data.update(rows=rows,index=min(range(len(rows)),key=lambda i:rows[i]['total']))
    validate(data)
    return data


def verify_pictures(data,folder,corpus):
    # Run exactly the patch configuration, raster decoder and lifting
    # inverse for each changed picture. No arithmetic encoder is needed.
    results = []
    raw = (corpus/'pic').read_bytes()
    for row in data['rows'][-4:]:
        start = r.clock()
        image = (folder(row)/row['sha256']).read_bytes()
        if r.digest(image)!=row['sha256'] or len(image)!=row['total']:
            raise ValueError('wrong picture image')
        kind,stride = row['key'].split('-')
        patch = list(selected(receipt(4))['key'])
        if kind=='pic16':
            patch[1] = 16
        defs = f.patch_view(patch)
        opts = [*r.flags('multi'),*['-D'+d.replace(' ','=') for d in defs]]
        source = (HERE/'region_codec.cpp').read_text()
        source = r.once(source,'fwrite(buf,1,N,stdout);',
                        'auto p=buf;'+unlift(len(raw),int(stride))+'fwrite(buf,1,N,stdout);')
        tool = r.s.backend().tool
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w/'picture.cpp').write_text(source)
            tool(w,'g++','-Oz','-ffp-contract=off','-I',str(HERE),*opts,
                 'picture.cpp','-o','picture')
            packet = image[-row['pic']:]
            t = r.clock()
            out = tool(w,'./picture',data=packet)
            decode = r.elapsed(t)
            if out!=raw:
                raise ValueError('lifted picture mismatch')
            results.append(dict(sha256=row['sha256'],packet=r.digest(packet),
                                output_sha256=r.digest(out),output_bytes=len(out),
                                decode=decode,timing=r.elapsed(start)))
    return results


def costs(data):
    search = sum(data[k]['cpu_s'] for k in
                 ('prepare','projection_search','compact_search','header_picture_search','deep_search'))
    decode = sum(x['replay']['cpu_s'] for x in data['replays'])
    pictures = sum(x['timing']['cpu_s'] for x in data['pictures'])
    proof = data['proof']['cpu_s']
    return dict(search=round(search,6),proof=proof,replays=round(decode,6),
                pictures=round(pictures,6),total=round(search+proof+decode+pictures,6))


def check(data):
    validate(data)
    rows = data['replays']
    expected = [selected(data)['sha256']]
    if data.get('deep_replays'):
        expected.extend(x['sha256'] for x in data['rows'][-2:])
    if [x['sha256'] for x in rows]!=expected:
        raise ValueError('missing replay')
    for x in rows:
        if x['output_bytes']!=3141622 or x['output_sha256']!=TARGET:
            raise ValueError('wrong output')
    if [x['sha256'] for x in data['pictures']]!=[x['sha256'] for x in data['rows'][-4:]]:
        raise ValueError('incomplete pictures')
    manifest = (HERE.parent/'calgary.sha256').read_text().splitlines()
    digest = next(x.split()[0] for x in manifest if x.split()[1]=='pic')
    for x in data['pictures']:
        if x['output_bytes']!=513216 or x['output_sha256']!=digest:
            raise ValueError('wrong picture output')
    if costs(data)!=data['cpu']:
        raise ValueError('CPU totals')


def bench(args):
    with tempfile.TemporaryDirectory() as tmp:
        grid,more = Path(tmp)/'grid',Path(tmp)/'more'
        grid.mkdir()
        more.mkdir()
        source = args.archive,args.calgary,args.incumbent
        first(grid,*source,args.jobs)
        compact(grid,args.jobs)
        second(more,*source)
        deep = Path(tmp)/'deep'
        deep.mkdir()
        second(deep,*source,deep=True)
        data = assemble(grid,more,deep)
        data['proof'] = prove(data)
        target = dict(r.cases(args.calgary))['calgary-solid']

        def folder(row):
            return next(p for p in (grid,more,deep) if (p/row['sha256']).exists())
        data['pictures'] = verify_pictures(data,folder,args.calgary)
        row = selected(data)
        data['replays'] = [replay(folder(row),row,target)]
        if args.deep_replays:
            data['deep_replays'] = True
            for pic in data['rows'][-2:]:
                data['replays'].append(replay(folder(pic),pic,target))
        data['cpu'] = costs(data)
        check(data)
        winner = data['rows'][data['index']]
        r.s.write(args.output,(folder(winner)/winner['sha256']).read_bytes())
        args.receipt.write_text(json.dumps(data,separators=(',',':'))+'\n')
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    run = sub.add_parser('bench')
    for name in ('archive','calgary','incumbent'):
        run.add_argument(name,type=Path)
    run.add_argument('--jobs',type=int,default=1)
    run.add_argument('--deep-replays',action='store_true',
                     help='also execute both depth-2048 picture programs in full')
    run.add_argument('--output',type=Path,required=True)
    run.add_argument('--receipt',type=Path,required=True)
    audit = sub.add_parser('check')
    audit.add_argument('--receipt',type=Path,default=HERE/'round11.json')
    args = parser.parse_args()
    if args.command=='bench':
        data = bench(args)
    else:
        data = json.loads(args.receipt.read_text())
        check(data)
        prove(data)
    print(data['rows'][data['index']],data['cpu'])


if __name__=='__main__':
    main()
