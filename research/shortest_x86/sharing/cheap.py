"""Price equivalent plan-23 state layouts in actual packed Calgary readers."""
import json
import sys
from pathlib import Path
from .run import HERE, X, check, clock, elapsed, generate, handoff, link, reader_inputs, sha256
from .verify import audit

def model(src, mask):
    def edit(old, new):
        nonlocal src
        check(src.count(old)==1)
        src=src.replace(old,new)
    if mask & 1:
        edit('U fails=0,hist=0,guess;', 'U fails=0,guess; H hist=0;')
    if mask & 2:
        edit('U idx[]={', 'H idx[]={')
    if mask & 4:
        edit('15872+(((hist>>8)&232)<<5)+(hist&31)', '15872+((hist>>3)&7424)+(hist&31)')
    if mask & 8:
        edit('U fails=0,', 'H fails=0; U ')
    if mask & 16:
        edit('float features[D],*rows[LAYERS],prob;', 'float features[D],prob; H rows[LAYERS];')
        edit('auto a=rows[j]=weights[idx[j]];', 'auto a=weights[rows[j]=idx[j]];')
        edit('rows[j][k]+=a*features[k]', 'weights[rows[j]][k]+=a*features[k]')
    if mask & 32:
        start=src.index('        z=z>8?8:')
        mid=src.index('        active=correction[',start)
        end=src.index('        U v=U(finalP',mid)
        active=src[mid:src.index('        z=z>8?8:',mid)]
        arg='float &z' if mask & 64 else 'float z'
        clip='z=z>8?8:z< -8?-8:z;'
        if mask & 64:
            code='prob=squash(z,p);'+active+'finalP=squash(z,p);'
        else:
            code=clip+'prob=squash(z,p);'+active+'finalP=squash(z,p);'
        src=src[:start]+code+src[end:]
        edit('    U forecast(',f"""    __attribute__((noinline)) static float squash({arg},U p){{
        {clip}
        Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float x=(2*p+1)*gain.f;
        return x/(x+(8191-2*p));
    }}
    U forecast(""")
    if mask & 128:
        start=src.index('        z=z>8?8:')
        mid=src.index('        active=correction[',start)
        end=src.index('        U v=U(finalP',mid)
        active=src[mid:src.index('        z=z>8?8:',mid)]
        body=src[start:mid].replace('prob=x/', 'float value=x/')
        src=src[:start]+'for(int pass=0;;pass++){'+body+'if(pass){finalP=value;break;}prob=value;'+active+'}'+src[end:]
    if mask >= 4096:
        for bit,func in [(4096,'U forecast('),(8192,'void learn(')]:
            if mask & bit:
                attr=('noinline','always_inline','optimize("Os")','cold')[(mask>>14)&3]
                edit(func,'__attribute__(('+attr+')) '+func)
    if mask & 3840:
        # Put frequently accessed scalars in reach of signed disp8 addressing.
        order = ('sfrha','shfra','shraf','frsha','hrfsa','srhfa','fsrha','shafr')[((mask>>8)&15)-1]
        fields = dict(s='U fails=0,hist=0,guess; float prob, finalP;',
                      f='float features[D];', r='float *rows[LAYERS];',
                      h='float hidden[16];', a='float *active;')
        edit('float hidden[16],correction[8][16],*active,finalP;', '')
        edit('U fails=0,hist=0,guess;', '')
        edit('float features[D],*rows[LAYERS],prob;',
             ' '.join(fields[x] for x in order)+' float correction[8][16];')
    return src

def root():
    report=json.loads((HERE/'report.json').read_text())
    best,case=audit(report)
    return best,case,generate(*report['rows'][case['index']]['plan'][1:])

def prefer(incumbent, candidate):
    """Stable ties avoid changing an already verified image for no saving."""
    return candidate if len(candidate) < len(incumbent) else incumbent


def search(w, control, masks):
    start=clock()
    sys.path.insert(0,str(X/'classes'))
    from shtuka import stride
    masks = list(masks)
    check(0 in masks and len(masks) == len(set(masks)))
    allowed = {r['mask'] for name in ('cheap', 'fold', 'fields', 'attrs', 'jointcheap')
               for r in json.loads((HERE/'packed'/(name+'.json')).read_text())['rows']}
    check(set(masks) <= allowed)
    best, _, src = root()
    blob=control.read_bytes()
    check(sha256(blob).hexdigest()==best['sha'])
    inner=handoff(blob)
    check(sha256(inner).hexdigest()==best['inner'])
    packet=inner[-(42581+best['main']+4573+18253):]
    w.mkdir()
    reader_inputs(w)
    (w/'main').write_bytes(packet[42581:-22826])
    winner=blob
    rows=[]
    for mask in masks:
        t=clock()
        (w/'adaptive_expert.h').write_text(model(src,mask))
        raw,meta=link(w,packet,False)
        if mask==0:
            check(raw==blob)
        small=stride(raw)
        check(sha256(handoff(small)).hexdigest()==meta['inner'])
        rows.append(dict(mask=mask,small=len(small),digest=sha256(small).hexdigest(),cost=elapsed(t),**meta))
        print(mask,len(small),flush=True)
        selected = prefer(winner, small)
        if selected is not winner:
            winner = selected
            (w/'winner.run').write_bytes(winner)
        (w/'prices.json').write_text(json.dumps(dict(rows=rows,cost=elapsed(start)),indent=2))

def replay(w, cache, target, winner, row):
    """Check the new model, arithmetic bytes, actual handoff and cached decode."""
    import hashlib
    import subprocess
    from .run import N, decoder, image, measure
    sys.path.insert(0,str(X/'classes'))
    from branch_search import CACHE
    from shtuka import verify
    t=clock()
    w.mkdir()
    best,case,src=root()
    for name,digest in CACHE.items():
        with (cache/name).open('rb') as f:
            check(hashlib.file_digest(f,'sha256').hexdigest()==digest)
    expected=target.read_bytes()
    verify(expected)
    blob=winner.read_bytes()
    check(sha256(blob).hexdigest()==row['digest'])
    inner=handoff(blob)
    check(sha256(inner).hexdigest()==row['inner'])
    packet=inner[-(42581+best['main']+4573+18253):]
    (w/'side').write_bytes(packet[-22826:-18253])
    reader_inputs(w)
    subprocess.run(['g++','-O3','-I',w,X/'precision/trace.cpp','-o',w/'trace'],check=True)
    measure(w,cache,model(src,row['mask']),N)
    check(sha256((w/'forecast').read_bytes()).hexdigest()==case['trace'])
    check((w/'main').read_bytes()==packet[42581:-22826])
    source=decoder(w,best['main'],False)
    check(image(w,source,packet)==inner)
    image(w,source,packet,True)
    out=subprocess.check_output([w/'image'],cwd=w)
    check(out==expected)
    return dict(cost=elapsed(t),image=row['digest'],trace=case['trace'],
                output=sha256(out).hexdigest(),size=len(out),native=False)


def filter_stride(blob):
    """After the mask stride rewrite, shorten both filter increments."""
    from struct import pack_into, unpack_from
    check(blob[232]==252 and blob[0x351:0x356]==bytes.fromhex('83c704ffc7'))
    check(blob[0x35b:0x35d]==bytes.fromhex('72d5'))
    out=bytearray(blob)
    for offset in (96,104,234,810,905):
        pack_into('<I',out,offset,unpack_from('<I',out,offset)[0]-3)
    for offset,old,delta in [(0x32f,107,-3),(0x33c,23,-2),(0x341,18,-2),(0x35c,213,3)]:
        check(out[offset]==old)
        out[offset]+=delta
    out[0x351:0x356]=bytes.fromhex('afae')
    return bytes(out)


def finish(work, cache, target):
    """Verify the cheapest selected layout with both loop reductions."""
    t=clock()
    rows=json.loads((work/'prices.json').read_text())['rows']
    row=min(rows,key=lambda r:r['small'])
    raw=(work/'winner.run').read_bytes()
    check(sha256(raw).hexdigest()==row['digest'])
    blob=filter_stride(raw)
    check(sha256(handoff(blob)).hexdigest()==row['inner'])
    row.update(digest=sha256(blob).hexdigest(),small=len(blob))
    exe=work/'final.run'
    exe.write_bytes(blob)
    exe.chmod(0o700)
    receipt=replay(work/'verification',cache,target,exe,row)
    receipt['all']=elapsed(t)
    (work/'replay.json').write_text(json.dumps(receipt,indent=2))
    return receipt


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('control',type=Path)
    parser.add_argument('cache',type=Path)
    parser.add_argument('target',type=Path)
    parser.add_argument('masks',nargs='+',type=int)
    args=parser.parse_args()
    check(0 in args.masks)
    search(args.work.resolve(),args.control,args.masks)
    print(finish(args.work.resolve(),args.cache.resolve(),args.target))
