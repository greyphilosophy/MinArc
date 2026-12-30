"""Target-first finite sets for General. All costs below are stored bytes."""
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb
from struct import Struct

from . import bitpack
from .transforms import step, run

BLOCK = 512
FIRST = (0, 2, 8, 10, 16, 20)
LAST = (0, 8, 18, 20)
SINGLES = tuple(sorted(set(FIRST + LAST)))
PROGRAMS = (b'',) + tuple(bytes([i]) for i in SINGLES) + tuple(map(bytes, product(FIRST, LAST)))
PAIRS = frozenset(p for p in PROGRAMS if len(p) == 2)
NATIVE = (b'OCM4', b'OC5A', b'OCSW')
U16 = Struct('<H')
ZERO, ONES, POWER, MASK = range(4)
PERIOD = {4:1, 5:2, 6:4, 7:8, 8:16}
LOW = {9:1, 10:2, 11:4, 12:8}
SHELL = {13:1, 14:2, 15:4, 16:8}
LABEL = ['zero','ones','power','mask','repeat1','repeat2','repeat4','repeat8','repeat16',
         'low1','low2','low4','raw','weight','weight2','weight4','weight8']


def width(size):
    """Byte length of the zero-based rank in a nonempty finite set."""
    if size < 1:
        raise ValueError('empty target')
    return ((size-1).bit_length()+7)//8


@lru_cache(maxsize=16384)
def shell_width(bits, weight):
    return width(comb(bits, weight))


def parts(n, count):
    return [(n*i//count, n*(i+1)//count) for i in range(count)]


def family(kind, n):
    """Model metadata and unavoidable index bytes before particular counts."""
    if kind in (ZERO, ONES):
        return 1, 0
    if kind in (POWER, MASK):
        return 1, width(8*n + int(kind == MASK))
    if kind in PERIOD:
        return 1, PERIOD[kind]
    if kind in LOW:
        return 1, (n*LOW[kind]+7)//8
    if kind in SHELL:
        return 1 + 2*SHELL[kind], 0
    raise ValueError('unknown target')


@lru_cache(maxsize=BLOCK)
def catalog(n):
    # One entry represents an entire family, including all weight vectors.
    menu = []
    for kind in range(len(LABEL)):
        if PERIOD.get(kind,1) > n or SHELL.get(kind,1) > n:
            continue
        setup, index = family(kind,n)
        menu.append((setup+index,kind,setup,index))
    return tuple(sorted(menu))


def _prefixes(kind):
    # Exact projections onto the first two little-endian bytes. On a
    # two-byte page allowing zero for POWER is a safe relaxation.
    if kind == ZERO:
        return [0]
    if kind == ONES:
        return [65535]
    if kind == POWER:
        return [0]+[1<<i for i in range(16)]
    if kind == MASK:
        return [(1<<i)-1 for i in range(17)]
    if kind == 4:
        return [257*i for i in range(256)]
    if kind in (9,10,11):
        return [a+256*b for a,b in product(range(1<<LOW[kind]),repeat=2)]
    return None


@lru_cache(maxsize=1)
def backward():
    """Generate only distinct target prefixes and invert the last step."""
    result = {}
    for k in range(len(LABEL)):
        ends = _prefixes(k)
        if ends is None:
            continue
        for op in (None,*SINGLES):
            states = (x.to_bytes(2,'little') for x in ends)
            result[k,op] = frozenset(states if op is None else (step(y,op,True) for y in states))
    return result


def schedule(x, shared, stats):
    """Join a forward and a reverse layer before running whole programs."""
    n = len(x)
    table = backward()
    middle = {op:step(x[:2],op) for op in FIRST}
    jobs = []
    for _, kind, setup, index in catalog(n):
        paths = PROGRAMS
        if n >= 2 and (kind,None) in table:
            paths = [p for p in PROGRAMS if
                     (middle[p[0]] if len(p)==2 else x[:2]) in table[kind,p[-1] if p else None]]
            stats['prefix_misses'] += len(PROGRAMS)-len(paths)
        if not paths:
            stats['unreachable_families'] += 1
            continue
        # A shared pair could cost just one token. Never charge its full
        # setup fee to every occurrence when ruling out a program.
        for token in (1,2):
            group = [p for p in paths if 1+int(len(p)==2 and not shared)==token]
            if group:
                jobs.append((setup+index+token,kind,token,setup,group))
    jobs.sort()
    return jobs


def belongs(kind, y):
    if kind == ZERO:
        return y.count(0)==len(y)
    if kind == ONES:
        return y.count(255)==len(y)
    if kind == POWER:
        return int.from_bytes(y,'little').bit_count()==1
    if kind == MASK:
        v = int.from_bytes(y,'little')
        return not v & (v+1)
    if kind in PERIOD:
        w = PERIOD[kind]
        return y[w:] == y[:-w]
    if kind in LOW:
        return kind == 12 or max(y) < 1<<LOW[kind]
    return kind in SHELL


def weight(y):
    return int.from_bytes(y,'little').bit_count()


def minimum(x, shared, stats):
    """Best inline route plus each pair able to save a byte if defined."""
    n = len(x)
    # An actual raw target is feasible. Do not speculate on unpriced transforms.
    best = (2+n, b'',12)
    discounts = {}
    cache = {b'':x}

    def state(p):
        if p not in cache:
            cache[p] = step(state(p[:-1]),p[-1])
        return cache[p]

    for bound, kind, token, setup, paths in schedule(x,shared,stats):
        if token + setup >= best[0]:
            stats['description_excluded'] += len(paths)
            continue
        if bound >= best[0]:
            stats['cardinality_excluded'] += len(paths)
            continue
        for p in paths:
            if bound >= best[0]:
                stats['closed_by_bound'] += 1
                break
            y = state(p)
            if not belongs(kind,y):
                stats['membership_excluded'] += 1
                continue
            cost = bound
            if kind in SHELL:
                # Each subgroup has C(m,r) choices. C(m,r) >=
                # 2^min(r,m-r) by choosing one bit from each disjoint pair.
                counts = [(8*(b-a),weight(y[a:b])) for a,b in parts(n,SHELL[kind])]
                floor = sum((min(r,m-r)+7)//8 for m,r in counts)
                # Reveal exact widths one at a time. A refinement must
                # pay back its extra metadata against its own parent.
                parent = 3 + shell_width(8*n,weight(y)) if SHELL[kind]>1 else None
                for m,r in counts:
                    if parent is not None and setup+floor >= parent:
                        break
                    if cost+floor >= best[0]:
                        break
                    floor += shell_width(m,r) - (min(r,m-r)+7)//8
                if parent is not None and setup+floor >= parent:
                    stats['dominated_refinements'] += 1
                    continue
                if cost+floor >= best[0]:
                    stats['shell_floor_excluded'] += 1
                    continue
                cost += floor
            stats['priced'] += 1
            if cost >= best[0]:
                continue
            inline = cost + int(shared and len(p)==2)
            if inline < best[0]:
                best = (inline,p,kind)
                discounts.clear()
            if shared and len(p)==2:
                discounts[p] = kind
    stats['forward_steps'] += len(cache)-1
    return best, discounts


def activate(offers):
    """At most one new two-op primitive. Installation costs two bytes."""
    votes = Counter(p for _, choices in offers for p in choices)
    macro = min(votes,key=lambda p:(-votes[p],p),default=None)
    if macro is None or votes[macro] <= 2:
        return None, 0
    return macro, votes[macro]-2


def plan(data, stats):
    offers = [minimum(data[i:i+BLOCK],len(data)>2*BLOCK,stats)
              for i in range(0,len(data),BLOCK)]
    macro, saving = activate(offers)
    stats['macro_savings'] += saving
    stats['blocks'] += len(offers)
    chosen = []
    for (cost,p,k), discounts in offers:
        if macro in discounts:
            p,k = macro,discounts[macro]
            cost -= 1
        stats['pick_'+LABEL[k]] += 1
        chosen.append((cost,p,k))
    return sum(c for c,_,_ in chosen)+2+2*int(macro is not None), macro, chosen


def rank_shell(x):
    """Rank fixed-weight bit strings in numeric order, MSB first."""
    m = len(x)*8
    v = int.from_bytes(x,'little')
    r = v.bit_count()
    ways = comb(m,r)
    width_bytes = width(ways)
    rank = 0
    for bits in range(m,0,-1):
        zero = ways*(bits-r)//bits
        if v>>(bits-1)&1:
            rank += zero
            ways -= zero
            r -= 1
        else:
            ways = zero
    return U16.pack(v.bit_count()) + rank.to_bytes(width_bytes,'little')


def unrank_shell(n, r, rank):
    m = n*8
    ways = comb(m,r)
    if rank >= ways:
        raise ValueError('rank outside shell')
    x = 0
    for bits in range(m,0,-1):
        zero = ways*(bits-r)//bits
        if rank >= zero:
            x |= 1<<(bits-1)
            rank -= zero
            ways -= zero
            r -= 1
        else:
            ways = zero
    return x.to_bytes(n,'little')


def body(kind,y):
    if kind in (ZERO, ONES):
        return b''
    if kind in (POWER, MASK):
        v = int.from_bytes(y,'little')
        return (v.bit_length()-int(kind==POWER)).to_bytes(family(kind,len(y))[1],'little')
    if kind in PERIOD:
        return y[:PERIOD[kind]]
    if kind in LOW:
        return bytes(bitpack._fields(y,LOW[kind]))
    return b''.join(rank_shell(y[a:b]) for a,b in parts(len(y),SHELL[kind]))


def serialize(data, result, native=False):
    cost, macro, choices = result
    out = bytearray([ord('Y'), int(native)*2 + int(macro is not None)])
    if macro is not None:
        out.extend(macro)
    for j, (price,p,k) in enumerate(choices):
        start = len(out)
        if p == macro:
            out.append(255)
        elif len(p)==2:
            out.extend([64+p[0],p[1]])
        else:
            out.append(p[0]+1 if p else 0)
        out.append(k)
        y = run(data[j*BLOCK:(j+1)*BLOCK],p)
        out.extend(body(k,y))
        if len(out)-start != price:
            raise ValueError('target price mismatch')
    if len(out)!=cost:
        raise ValueError('target total mismatch')
    return bytes(out)


def decode(packet,n):
    """Return raw data or a byte-exact native outcome packet for read_outcome."""
    if len(packet)<2 or packet[0]!=89 or packet[1]>3 or n<=0:
        raise ValueError('invalid target member')
    pos = 2

    def take(k):
        nonlocal pos
        if pos+k > len(packet):
            raise ValueError('truncated target member')
        b = packet[pos:pos+k]
        pos += k
        return b

    native = bool(packet[1]&2)
    length = (n+8191)//8192 if native else n
    length = (length+3)//4 if native else length
    macro = None
    if packet[1]&1:
        macro = take(2)
        if macro not in PAIRS:
            raise ValueError('invalid macro')
    out = bytearray()
    for i in range(0,length,BLOCK):
        size = min(length-i,BLOCK)
        token = take(1)[0]
        if token==255 and macro is not None:
            p = macro
        elif 64<=token<86:
            p = bytes([token-64,take(1)[0]])
            if p not in PAIRS:
                raise ValueError('invalid pair')
        elif token==0:
            p = b''
        elif token-1 in SINGLES:
            p = bytes([token-1])
        else:
            raise ValueError('invalid target instruction')
        kind = take(1)[0]
        _, index = family(kind,size)
        if kind in (ZERO,ONES):
            y = bytes([255*kind])*size
        elif kind in (POWER,MASK):
            j = int.from_bytes(take(index),'little')
            if j>=8*size+int(kind==MASK):
                raise ValueError('invalid numeric rank')
            y = ((1<<j)-int(kind==MASK)).to_bytes(size,'little')
        elif kind in PERIOD:
            w = PERIOD[kind]
            if w>size:
                raise ValueError('invalid period')
            y = (take(w)*((size+w-1)//w))[:size]
        elif kind in LOW:
            y, _ = bitpack.unpack(LOW[kind],take(index),size)
        else:
            if SHELL[kind]>size:
                raise ValueError('invalid subdivision')
            pieces = []
            for a,b in parts(size,SHELL[kind]):
                r, = U16.unpack(take(2))
                w = shell_width(8*(b-a),r)
                pieces.append(unrank_shell(b-a,r,int.from_bytes(take(w),'little')))
            y = b''.join(pieces)
        out.extend(run(y,p,True))
    if native:
        header = take(25)
        if (header[:4] not in NATIVE or int.from_bytes(header[4:8],'little')!=n
                or header[12:14]!=b'\x08\x07' or header[24]!=4 or len(packet)-pos<5):
            raise ValueError('invalid outcome wrapper')
        return header+bytes(out)+packet[pos:]
    if pos!=len(packet):
        raise ValueError('trailing target data')
    return bytes(out)


def ledger(frame):
    return Counter(prior_bytes=frame, selected_bytes=frame, raw_bytes=frame)


def choose(data, prior, stats, frame):
    raw = plan(data,stats)
    stats['raw_bytes'] += frame+raw[0]
    stats['prior_bytes'] += frame+len(prior)
    result = prior
    if raw[0] < len(result):
        result = serialize(data,raw)
        if decode(result,len(data)) != data:
            raise ValueError('raw target replay')
    if prior[:4] in NATIVE and prior[12:14]==b'\x08\x07' and prior[24:25]==b'\x04':
        end = 25+(len(data)+32767)//32768
        actions = prior[25:end]
        route = plan(actions,stats)
        stats['guidance_bytes'] += len(actions)
        stats['guidance_replacement'] += route[0]
        if route[0]+len(prior)-len(actions)<len(result):
            result = serialize(actions,route,True)+prior[:25]+prior[end:]
            if decode(result,len(data)) != prior:
                raise ValueError('native target replay')
            stats['guidance_wins'] += 1
    stats['selected_bytes'] += frame+len(result)
    stats['wins'] += int(result is not prior)
    return result
