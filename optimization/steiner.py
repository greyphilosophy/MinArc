"""Exact page search over an explicit menu of optional shared predictors."""
import struct
import zlib
from .graph_codec import _blocks, _xor
from .segments import _inflate
from .reconstruction import Action, arborescence, bounded

ROOT, HUB = 255, 8
HEADER = struct.Struct('<BBH')
SPLIT = struct.Struct('<BH')
FLIP = bytes(reversed(range(256)))


def move(x, op):
    if op & 1:
        x = x[::-1]
    return x.translate(FLIP) if op & 2 else x


def meet(src, target):
    # Reverse and complement commute and are their own inverses.
    forward = {move(src,i):i for i in (1,0)}
    for j in (0,2):
        midpoint = move(target,j)
        if midpoint in forward:
            return forward[midpoint] ^ j
    return None


def edge(x, depth=2):
    """Nested two-node trees. Equal halves may be independently rooted."""
    if not x:
        raise ValueError('empty edge')
    best = b'\0'+x
    if len(x)>=8:
        best = min(best,b'\1'+zlib.compress(x,6,-15),key=len)
    if not depth or len(x)<64 or len(x)%2 or len(best)<=5:
        return best
    half = len(x)//2
    a, b = x[:half], x[half:]
    left, right = edge(a,depth-1), edge(b,depth-1)
    diff = edge(_xor(a,b),depth-1)
    for mode, first, second in ((2,left,diff),(3,right,diff),(4,left,right)):
        if SPLIT.size+len(first)+len(second)<len(best):
            best = SPLIT.pack(mode,len(first))+first+second
    return best


def restore(code, n, depth=2):
    if n<1 or not code:
        raise ValueError('missing edge')
    mode = code[0]
    if mode==0 and len(code)==n+1:
        return code[1:]
    if mode==1:
        return _inflate(code[1:],n)
    if (mode not in (2,3,4) or not depth or n<64 or n%2 or len(code)<3):
        raise ValueError('invalid nested record')
    cut = SPLIT.size+SPLIT.unpack_from(code)[1]
    x = restore(code[SPLIT.size:cut],n//2,depth-1)
    y = restore(code[cut:],n//2,depth-1)
    if mode==4:
        return x+y
    z = _xor(x,y)
    return x+z if mode==2 else z+x


def record(i, parent, data):
    return HEADER.pack(i,parent,len(data))+data


def link(i, parent, src, target):
    pred = src[:len(target)].ljust(len(target),b'\0')
    op = meet(pred,target)
    if op is not None:
        return record(i,parent,bytes([op]))
    # Residual subtrees have one split level. The parent already exists.
    return record(i,parent,b'\4'+edge(_xor(pred,target),1))


def hubs(blocks, tree):
    # Rank by the old root-edge cut load. This generates hypotheses only.
    order = sorted(range(len(blocks)),
                   key=lambda i:(-sum(w for mask,w in tree.cuts if mask>>i&1),i))
    width = len(blocks[0])
    data = [int.from_bytes(blocks[i],'little') for i in order]
    seen = set(blocks)
    for i in range(0,len(data)-2,3):
        a,b,c = data[i:i+3]
        proto = ((a&b)|(a&c)|(b&c)).to_bytes(width,'little')
        if proto not in seen:
            seen.add(proto)
            yield proto


def solve(page, prune=True, crosscheck=False):
    lengths = _blocks(len(page))
    width = lengths[0]
    blocks = [page[i:i+width] for i in range(0,len(page),width)]
    n = len(blocks)
    records = [record(i,ROOT,edge(x)) for i,x in enumerate(blocks)]
    records += [link(i,j,y,x) for i,x in enumerate(blocks)
                for j,y in enumerate(blocks) if i!=j]

    def tree_for(rows):
        menu = [Action(1<<r[0],0 if r[1] in (ROOT,HUB) else 1<<r[1],len(r))
                for r in rows]
        plan = arborescence(n,menu)
        if crosscheck and bounded(n,menu).cost!=plan.cost:
            raise ValueError('subset optimum differs')
        return plan, b''.join(rows[i] for i in plan.order)

    base,best = tree_for(records)
    result = dict(tree=len(best),hub=False,proposals=[],blocks=n)
    for h in hubs(blocks,base):
        seed = record(HUB,ROOT,edge(h))
        extra = [link(i,HUB,h,x) for i,x in enumerate(blocks)]
        discount = sum(max(0,sum(w for mask,w in base.cuts if mask>>i&1)-len(r))
                       for i,r in enumerate(extra))
        bound = len(seed)+base.cost-discount
        trial = dict(seed=len(seed),discount=discount,lower=bound)
        result['proposals'].append(trial)
        if prune and bound>=len(best):
            continue
        plan,body = tree_for(records+extra)
        trial['price'] = len(seed)+plan.cost
        if trial['price']<bound:
            raise ValueError('unsound hub bound')
        if trial['price']<len(best):
            best = seed+body
            result.update(hub=True,uses=sum(j>=len(records) for j in plan.order))
    result['minimum'] = len(best)
    return best,result


def read(body,n):
    if not 1<=n<=65536:
        raise ValueError('bad page')
    sizes = _blocks(n)
    ready = {}
    pos = 0
    while pos<len(body):
        if len(body)-pos<HEADER.size:
            raise ValueError('short record')
        i,parent,m = HEADER.unpack_from(body,pos)
        if (i in ready or (i>=len(sizes) and i!=HUB) or
                (i==HUB and (pos or parent!=ROOT))):
            raise ValueError('invalid node')
        pos += HEADER.size
        if not m or pos+m>len(body):
            raise ValueError('bad record length')
        code = body[pos:pos+m]
        pos += m
        size = sizes[0] if i==HUB else sizes[i]
        if parent==ROOT:
            ready[i] = restore(code,size)
        else:
            if parent not in ready:
                raise ValueError('missing parent')
            pred = ready[parent][:size].ljust(size,b'\0')
            if code[0]==4:
                ready[i] = _xor(pred,restore(code[1:],size,1))
            elif len(code)==1 and code[0]<4:
                ready[i] = move(pred,code[0])
            else:
                raise ValueError('invalid path')
    if len(ready)-(HUB in ready)!=len(sizes):
        raise ValueError('missing terminal')
    return b''.join(ready[i] for i in range(len(sizes)))
