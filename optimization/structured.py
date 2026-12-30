"""Search for executable layouts. No corpus file names enter the reader."""
from collections import Counter
from itertools import pairwise
from math import sqrt
from struct import pack

from .layout import WORD, number


def order(blocks):
    """Start with the longest training prefix, follow similar byte pairs."""
    text = [sum(v in (9,10,13) or 32<=v<127 for v in b) > .88*len(b) for b in blocks]
    counts = [Counter(pairwise(b)) for b in blocks]
    norm = [sqrt(sum(v*v for v in c.values())) or 1 for c in counts]
    pending = set(range(len(blocks)))
    result = [max(pending, key=lambda i: (len(blocks[i]), -i))]
    pending.remove(result[0])
    while pending:
        a = result[-1]
        def score(i):
            x,y = sorted((counts[i],counts[a]), key=len)
            return text[i]==text[a], sum(v*y.get(k,0) for k,v in x.items())/(norm[a]*norm[i]), -i
        result.append(max(pending,key=score))
        pending.remove(result[-1])
    return result


def records(data):
    """Find runs of representable samples. Leave isolated exceptions inside a run."""
    if len(data)%4 or len(data)<128:
        return []
    spans = []
    for i,(v,) in enumerate(WORD.iter_unpack(data)):
        if number(v) is not None:
            if not spans or i-spans[-1][1]>=8:
                spans.append([i,i+1])
                if len(spans)>1024:
                    return []
            else:
                spans[-1][1]=i+1
    if not spans or sum(b-a for a,b in spans)*8<len(data):
        return []
    pos=0
    lengths=[]
    for a,b in spans:
        lengths.extend([4*a-pos,4*(b-a)])
        pos=4*b
    if pos<len(data):
        lengths.extend([len(data)-pos,0])
    return lengths


def row_width(data):
    """Rank divisors by sampled vertical bit agreement above the marginal rate."""
    n=len(data)
    if n<1024:
        return 0
    sample=data[::max(1,n//2048)]
    density=sum(v.bit_count() for v in sample)/(8*len(sample))
    if .15<density<.85 and len(set(sample))>100 or sum(32<=v<127 for v in sample)>.85*len(sample):
        return 0
    best=0
    floor=2*density*(1-density)*.78
    for w in range(8,min(1024,n//8)+1):
        if n%w:
            continue
        indices=range(w,n,max(1,(n-w)//2048))
        loss=sum((data[i]^data[i-w]).bit_count() for i in indices)/(8*len(indices))
        if loss<floor:
            floor,best=loss,w
    return best


# Byte-pair grammar. Each new symbol uses an unused byte and refers only
# to earlier rules. No rule is interpreted as a machine instruction.
def grammar(data):
    rules=bytearray()
    spare=sorted(set(range(256))-set(data))
    while spare and len(rules)<3*32:
        pairs=Counter(pairwise(data))
        if not pairs:
            break
        (a,b),_=pairs.most_common(1)[0]
        key=bytes((a,b))
        if data.count(key)<=3:
            break
        code=spare.pop()
        rules.extend((code,a,b))
        data=data.replace(key,bytes([code]))
    return bytes([len(rules)//3])+rules+data


def expand(data):
    n=data[0]
    body=data[1+3*n:]
    for i in reversed(range(n)):
        code,a,b=data[1+3*i:4+3*i]
        body=body.replace(bytes([code]),bytes([a,b]))
    return body


def prepare(work):
    from .sfx import tool, BASE
    tool(work,'g++','-std=c++17','-O3','-ffp-contract=off',BASE/'prepare.cpp','-o','fields')


def arrange(blocks, level, work):
    from .sfx import tool
    idx=order(blocks)
    pos=[0]
    for b in blocks:
        pos.append(pos[-1]+len(b))
    program=bytearray()
    body=bytearray()
    tile=None
    for i in idx:
        b=blocks[i]
        n=len(b)
        program.extend(pack('<II',pos[i],n))
        if level==1:
            body.extend(b)
            continue
        runs=records(b)
        w=row_width(b)
        if runs:
            y=tool(work,'./fields','encode',str(n),data=b)
            if tool(work,'./fields','decode',str(n),data=y)!=b:
                raise ValueError('adaptive rank round trip failed')
            if level==2:
                runs=[0,n]
            program.extend(pack('<BH',1,len(runs)//2))
            pref,values=bytearray(),bytearray()
            at=0
            for j,length in enumerate(runs):
                program.extend(pack('<I',length))
                (values if j%2 else pref).extend(y[at:at+length])
                at+=length
            y=pref+values
            body.extend(b''.join(y[k::4] for k in range(4)))
        elif w and level>=4 and tile is None and n<pos[-1]:
            program.extend(pack('<BI',3,w))
            tile=(b,w)
        elif w:
            program.extend(pack('<BI',2,w))
            for j in range(n-w,-1,-w):
                body.extend(b[j:j+w])
        else:
            program.append(0)
            body.extend(b)
    return bytes(body),bytes(program),tile


NAMES=('sharedOrder','adaptiveNumbers','records','spatial','recursive')


def split(data, lengths):
    if not (isinstance(lengths,list) and 1<=len(lengths)<=256 and
            all(type(n) is int and n>0 for n in lengths) and
            sum(lengths)==len(data)<=1<<26):
        raise ValueError('regions must be 1..256 positive byte lengths covering at most 64 MiB')
    at=0
    result=[]
    for n in lengths:
        result.append(data[at:at+n])
        at+=n
    return result


def link(work, level, total, n, packet, plan, tile):
    from .sfx import compact_switch, tiny
    payload,flags=compact_switch(packet,n)
    program=grammar(plan) if level==5 else plan
    if level==5 and expand(program)!=plan:
        raise ValueError('invalid reader grammar')
    flags.extend([f'-DLEVEL={level}',f'-DRESULT_LENGTH={total}',f'-DPLAN_SIZE={len(plan)}',
                  f'-DPROGRAM_SIZE={len(program)}','-ffp-contract=off'])
    if tile:
        flags.append('-DRASTER')
    (work/'payload').write_bytes(payload)
    (work/'program').write_bytes(program)
    (work/'tile').write_bytes(tile)
    tiny(work,n,flags)
    return dict(payload=len(payload)+len(tile),ocsw=len(payload),raster=len(tile),
                program_bytes=len(program),expanded_bytes=len(plan))


def variants(data, lengths, work, outcomes, causal=False):
    from .sfx import tool
    blocks=split(data,lengths)
    prepare(work)
    for level in range(1,5):
        body,program,picture=arrange(blocks,level,work)
        packet=outcomes(body,work,True)[-1]
        if causal and level==3:
            records_input=body,program,packet
        tile=b''
        if picture:
            x,width=picture
            tile=tool(work,'./fields','tile',str(len(x)),str(width),data=x)
        yield NAMES[level-1],link(work,level,len(data),len(body),packet,program,tile)
    # Same fitted stream and same inverse program. Charge the grammar and
    # the native interpreter once, with no assumption that factoring wins.
    yield NAMES[4],link(work,5,len(data),len(body),packet,program,tile)
    if causal:
        from .causal import variants as extra
        yield from extra(work, *records_input, outcomes)
