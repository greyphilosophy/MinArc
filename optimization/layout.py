"""Reversible region programs. The decoder receives lengths, order and trees."""
from struct import Struct

U16,U32 = Struct('<H'),Struct('<I')
WORD = Struct('>I')
OPS = ('id','reverse','rows','spatial','numeric','lanes','then','split','repeat')
LIMIT = 64


def check(ok):
    if not ok:
        raise ValueError('invalid layout program')


# Map a normalized subset of base-16, sign-magnitude floating-point words
# onto a contiguous signed scale. Unusual words and headers remain lossless.
SCALE = []
MAXIMUM = 0
for exponent in range(63,70):
    shift = max(8,22-4*(exponent-63))
    start = MAXIMUM+1
    MAXIMUM += (15<<20)>>shift
    SCALE.append((start,MAXIMUM,shift))
TAG = 0xf0000000


def number(w):
    e = ((w>>24)&127)-63
    if not 0<=e<len(SCALE):
        return None
    base,_,shift = SCALE[e]
    frac = (w&0xffffff)-(1<<20)
    if frac<0 or frac % (1<<shift):
        return None
    v = base+(frac>>shift)
    return -v if w>>31 else v


def word(v):
    for e,(lo,hi,shift) in enumerate(SCALE):
        if lo<=abs(v)<=hi:
            return ((63+e+128*(v<0))<<24) | ((1<<20)+((abs(v)-lo)<<shift))
    raise ValueError('bad sample index')


def numeric(x,order,undo):
    out = bytearray(x)
    prev = older = 0
    for i in range(0,len(x)-3,4):
        w, = WORD.unpack_from(x,i)
        # Predicted signed rank, clipped so every possible difference fits.
        prediction = max(-MAXIMUM,min(MAXIMUM,prev if order==1 else 2*prev-older))
        v = number(w)
        result = w
        if v is not None:
            delta = v-prediction
            result = TAG+2*abs(delta)-int(delta<0)
        elif TAG<=w<=TAG+4*MAXIMUM:
            z = w-TAG
            candidate = prediction + ((z>>1)^-(z&1))
            if 0<abs(candidate)<=MAXIMUM:
                result = word(candidate)
        WORD.pack_into(out,i,result)
        older,prev = prev,(number(result) if undo else v) or 0
    return bytes(out)


def spatial(x,width,undo):
    out = bytearray(x)
    past = out if undo else x
    for i in range(width,len(x)):
        north = past[i-width]
        west = past[i-1] if i%width else 0
        corner = past[i-width-1] if i%width else 0
        out[i] ^= (west & north) | ((west | north) & ~corner)
    return bytes(out)


def run(x,p,undo=False):
    op = p[0]
    if op=='id':
        return x
    if op=='reverse':
        return x[::-1]
    if op=='then':
        a,b = (p[2],p[1]) if undo else p[1:]
        return run(run(x,a,undo),b,undo)
    if op=='split':
        i = p[1]
        return run(x[:i],p[2],undo)+run(x[i:],p[3],undo)
    w = p[1]
    if op=='repeat':
        for _ in range(w):
            x = run(x,p[2],undo)
        return x
    if op=='rows':
        return b''.join(x[i:i+w] for i in reversed(range(0,len(x),w)))
    if op=='lanes':
        if not undo:
            return b''.join(x[i::w] for i in range(w))
        out = bytearray(len(x))
        size = len(x)//w
        for i in range(w):
            out[i::w] = x[i*size:(i+1)*size]
        return bytes(out)
    if op=='numeric':
        return numeric(x,w,undo)
    check(op=='spatial')
    return spatial(x,w,undo)


def emit(p,depth=0):
    check(depth<12 and type(p) is list and p and p[0] in OPS)
    op = p[0]
    head = bytes([OPS.index(op)])
    args = p[1:]
    for a in args:
        check(type(a) is list or type(a) is int and 0<a<2**32)
    if op in ('id','reverse'):
        check(not args)
        return head
    if op in ('then','split','repeat'):
        check(len(args)=={'then':2,'split':3,'repeat':2}[op])
        if op!='then':
            check(type(args[0]) is int)
            head += U32.pack(args.pop(0))
        return head+b''.join(emit(a,depth+1) for a in args)
    check(len(args)==1 and type(args[0]) is int and args[0]<=65535)
    return head+U16.pack(args[0])


def encode_plan(lengths,order,trees):
    n = len(lengths)
    check(0<n<=256 and len(order)==len(trees)==n and
          all(type(i) is int for i in order) and sorted(order)==list(range(n)) and
          all(type(v) is int and 0<v<2**32 for v in lengths))
    wire = b'X'+bytes([n-1])+b''.join(U32.pack(v) for v in lengths)+bytes(order)
    wire += b''.join(emit(p) for p in trees)
    parse(wire,sum(lengths))
    return wire


def parse(data,n):
    pos = 0

    def take(k):
        nonlocal pos
        check(pos+k<=len(data))
        pos += k
        return data[pos-k:pos]

    def tree(size,depth=0):
        check(depth<12)
        k = take(1)[0]
        check(k<len(OPS))
        op = OPS[k]
        if op in ('id','reverse'):
            return [op],1
        if op in ('then','split'):
            a = U32.unpack(take(4))[0] if op=='split' else size
            check(0<a<=size and (op=='then' or a<size))
            l,c = tree(a,depth+1)
            r,d = tree(size-a if op=='split' else size,depth+1)
            check(c+d<=LIMIT)
            return ([op,a,l,r] if op=='split' else [op,l,r]),c+d
        if op=='repeat':
            count, = U32.unpack(take(4))
            child,c = tree(size,depth+1)
            check(1<=count and count*c<=LIMIT)
            return [op,count,child],count*c
        w, = U16.unpack(take(2))
        check(w>0)
        if op=='numeric':
            check(w in (1,2))
        elif op in ('rows','lanes'):
            check(size%w==0)
        else:
            check(w<=size)
        return [op,w],1

    check(take(1)==b'X')
    num = take(1)[0]+1
    lengths = [U32.unpack(take(4))[0] for _ in range(num)]
    order = list(take(num))
    check(min(lengths)>0 and sum(lengths)==n and sorted(order)==list(range(num)))
    trees = [tree(size)[0] for size in lengths]
    return (lengths,order,trees),pos


def apply(x,plan,undo=False):
    lengths,order,trees = plan
    check(len(x)==sum(lengths))
    blocks = [None]*len(order)
    start = 0
    for i in order if undo else range(len(order)):
        end = start+lengths[i]
        blocks[i] = run(x[start:end],trees[i],undo)
        start = end
    return b''.join(blocks if undo else (blocks[i] for i in order))


def programs(spec,n):
    check(type(spec) is dict and set(spec)=={'lengths','plans'})
    lengths,plans = spec['lengths'],spec['plans']
    check(type(lengths) is list and type(plans) is list and 1<=len(plans)<=64)
    wires = []
    for row in plans:
        check(type(row) is dict and set(row)=={'order','trees'} and
              type(row['order']) is list and type(row['trees']) is list)
        wire = encode_plan(lengths,row['order'],row['trees'])
        check(sum(lengths)==n)
        if wire not in wires:
            wires.append(wire)
    return wires


def wrap(native):
    from collections import Counter
    from . import sets
    if native[12:14]!=b'\x08\x07' or native[24:25]!=b'\4':
        return native
    n = int.from_bytes(native[4:8],'little')
    end = 25+(n+32767)//32768
    guide = native[25:end]
    candidate = sets.encode(guide,True,sets.plan(guide,4,Counter()))+native[:25]+native[end:]
    if len(candidate)<len(native):
        check(sets.decode(candidate,n)==native)
        return candidate
    return native


def offer(x,wire,fit):
    plan,end = parse(wire,len(x))
    check(end==len(wire))
    transformed = apply(x,plan)
    check(apply(transformed,plan,True)==x)
    natives = fit(transformed)
    wrapped = [wrap(b) for b in natives]
    winner = min(range(len(wrapped)),key=lambda i:len(wrapped[i]))
    result = wire+wrapped[winner]
    return result,dict(program=len(wire),native=[len(b) for b in natives],
                       wrapped=[len(b) for b in wrapped],winner=winner,member=len(result))


def recover(packet,n,read):
    from . import sets
    plan,p = parse(packet,n)
    body = packet[p:]
    if body[:2]==b'S\1':
        body = sets.decode(body,n)
    check(len(body)>=31 and body[:4] in (b'OCM4',b'OC5A',b'OCSW') and
          int.from_bytes(body[4:8],'little')==n)
    return apply(read(body),plan,True)


def choose(prior,offers):
    winner = -1
    for i,candidate in enumerate(offers):
        if len(candidate)<len(prior):
            prior,winner = candidate,i
    return prior,winner


def alternatives(p,depth=0):
    """Expand choice nodes anywhere in a program, with a bounded product."""
    check(depth<12 and type(p) is list and p and type(p[0]) is str)
    op = p[0]
    if op=='choice':
        check(len(p)>1)
        for child in p[1:]:
            yield from alternatives(child,depth+1)
    elif op in ('then','split','repeat'):
        check(len(p)==(4 if op=='split' else 3))
        if op=='repeat':
            for b in alternatives(p[2],depth+1):
                yield [op,p[1],b]
        else:
            for a in alternatives(p[-2],depth+1):
                for b in alternatives(p[-1],depth+1):
                    yield [*p[:-2],a,b]
    else:
        yield p


def generate(spec):
    from itertools import islice,product
    check(type(spec) is dict and set(spec)=={'lengths','plans'} and
          type(spec['plans']) is list and 1<=len(spec['plans'])<=64)
    plans = []
    for row in spec['plans']:
        check(type(row) is dict and set(row)=={'order','trees'} and
              type(row['trees']) is list and 1<=len(row['trees'])<=256)
        choices = []
        total = 1
        for p in row['trees']:
            pool = list(islice(alternatives(p),65))
            total *= len(pool)
            check(total+len(plans)<=64)
            choices.append(pool)
        plans.extend(dict(order=row['order'],trees=list(t)) for t in product(*choices))
    return dict(lengths=spec['lengths'],plans=plans)


def upgrade(data,prior,spec,evaluate):
    """Price complete packets against the actual single-frame incumbent."""
    from minarc import HEADER,FRAME
    from hashlib import sha256
    wires = programs(generate(spec),len(data))
    header = HEADER.size+FRAME.size
    check(len(prior)>=header)
    records = []
    def candidates():
        for wire in wires:
            packet,row = evaluate(wire)
            check(packet.startswith(wire) and len(packet)==row['member'])
            records.append(row)
            yield packet
    member,index = choose(prior[header:],candidates())
    stats = dict(prior_bytes=len(prior),selected_bytes=header+len(member),
                 winner=index,plans=records)
    if index<0:
        return prior,stats
    _,n,chunk,digest = HEADER.unpack_from(prior)
    check(n==len(data) and n<=(chunk&0x7fffffff) and digest==sha256(data).digest())
    blob = HEADER.pack(b'MNX1',n,chunk&0x7fffffff,digest)
    blob += FRAME.pack(n,len(member),sha256(member).digest())+member
    return blob,stats
