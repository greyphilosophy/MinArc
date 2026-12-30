"""Certified finite set partitions. All prices are whole wire bytes."""
from collections import Counter
from functools import lru_cache
from math import comb
from .targets import NATIVE, width, decode as unwrap

ALPH = [tuple(i for i in range(4) if m >> i & 1) for m in range(16)]
DIGITS = [bytes(b >> i & 3 for i in (0,2,4,6)) for b in range(256)]
HIST = 96


def require(ok):
    if not ok:
        raise ValueError("invalid set record or certificate")


def counts(x):
    digits = b''.join(DIGITS[b] for b in x)
    return tuple(digits.count(i) for i in range(4))


def multinomial(h):
    a,b,c,d = h
    return comb(a+b+c+d,a)*comb(b+c+d,b)*comb(c+d,c)


def size(n, desc):
    k = desc[0]
    if k == HIST:
        h = (*desc[1:], n-sum(desc[1:]))
        require(min(h)>=0)
        return multinomial(h)
    if 36 <= k < HIST:
        mask, i = divmod(k-32,4)
        r = desc[1]
        require(i in ALPH[mask] and r<=n)
        return comb(n,r)*(mask.bit_count()-1)**(n-r)
    require(1<=k<=31 and k!=16)
    m = (k&15).bit_count()
    return m**n - ((m-1)**n if k>=16 else 0)


@lru_cache(16)
def relations(support):
    # One missing observed symbol rules out the entire downset of
    # alphabets omitting it. Disjoint alphabets need no further tests.
    disjoint = {m for m in range(1,16) if not m & support}
    excluded = set(disjoint)
    for i in ALPH[support]:
        parent = 15 ^ (1<<i)
        excluded.update(m for m in range(1,16) if m & parent == m)
    return tuple(m for m in range(1,16) if m not in excluded), len(disjoint)


def best(h, stats):
    n = sum(h)
    support = sum(1<<i for i,r in enumerate(h) if r)
    valid, disjoint = relations(support)
    stats['disjoint'] += disjoint
    stats['inclusion'] += 15-disjoint-len(valid)
    # A larger alphabet cannot improve a plain rank or a fixed-count
    # intersection. Difference families still need their own tests.
    stats['dominated'] += len(valid)-1
    m = support.bit_count()
    options = [(2+width(m**n), bytes([support]))]
    for mask in valid:
        if h[mask.bit_length()-1]:
            a = mask.bit_count()
            options.append((2+width(a**n-(a-1)**n),bytes([16+mask])))
            stats['difference'] += 1
    for i in ALPH[support]:
        r = h[i]
        if r<256:
            options.append((3+width(comb(n,r)*(m-1)**(n-r)),bytes([32+4*support+i,r])))
            stats['intersection'] += 1
    if max(h[:3])<256:
        options.append((5+width(multinomial(h)),bytes([HIST,*h[:3]])))
    return min(options)


def floor_price(h):
    """Unpruned oracle over all masks. Include zero-count anchors too."""
    n = sum(h)
    prices = []
    for mask in range(1,16):
        a = ALPH[mask]
        if sum(h[i] for i in a)!=n:
            continue
        m = len(a)
        prices.append(2+width(m**n))
        if h[a[-1]]:
            prices.append(2+width(m**n-(m-1)**n))
        for i in a:
            r = h[i]
            if r<256:
                prices.append(3+width(comb(n,n-r)*(m-1)**(n-r)))
    if all(v<256 for v in h[:3]):
        prices.append(5+width(comb(n,h[3])*comb(n-h[3],h[2])*comb(h[0]+h[1],h[0])))
    return min(prices)


def walk(n, desc, digits=None, rank=0):
    """Lexicographic enumerative encoding or decoding by suffix counts."""
    k = desc[0]
    if k==HIST:
        alphabet = ALPH[15]
        left = [*desc[1:],n-sum(desc[1:])]
    elif k>=36:
        mask, anchor = divmod(k-32,4)
        alphabet = ALPH[mask]
        r = desc[1]
    else:
        alphabet = ALPH[k&15]
    pending = 16<k<32
    ways = size(n,desc)
    require(0<=rank<ways)
    out = bytearray()
    for t in range(n,0,-1):
        for symbol in alphabet:
            if k==HIST:
                sub = ways*left[symbol]//t
            elif k>=36:
                yes = ways*r//t
                sub = yes if symbol==anchor else (ways-yes)//(len(alphabet)-1)
            else:
                sub = len(alphabet)**(t-1)
                if pending and symbol!=alphabet[-1]:
                    sub -= (len(alphabet)-1)**(t-1)
            if digits is not None:
                if symbol!=digits[n-t]:
                    rank += sub
                    continue
            elif rank>=sub:
                rank -= sub
                continue
            require(sub>0)
            out.append(symbol)
            ways = sub
            if k==HIST:
                left[symbol] -= 1
            elif k>=36:
                r -= int(symbol==anchor)
            elif symbol==alphabet[-1]:
                pending = False
            break
        else:
            raise ValueError('outside set')
    return rank if digits is not None else bytes(out)


def boundaries(n, step):
    return [*range(0,n,step),n]


def edges(points,j):
    for i in range(j-1,-1,-1):
        if points[j]-points[i]>64:
            break
        yield i


def verify(x, step, potentials, path):
    """All-edge dual inequalities and a matching feasible path."""
    points = boundaries(len(x),step)
    require(len(potentials)==len(points) and potentials[0]==0)
    for j,b in enumerate(points[1:],1):
        for i in edges(points,j):
            require(potentials[j]<=potentials[i]+floor_price(counts(x[points[i]:b])))
    start = cost = 0
    for j,desc in path:
        require(start<j<len(points) and start in edges(points,j))
        y = x[points[start]:points[j]]
        h = counts(y)
        k = desc[0]
        require(len(desc)==(4 if k==HIST else 2 if k>=36 else 1))
        if k==HIST:
            require(tuple(desc[1:])==h[:3])
        else:
            mask = (k-32)//4 if k>=36 else k&15
            require(0<mask<16 and sum(h[i] for i in ALPH[mask])==sum(h))
            if k>=36:
                require(h[k%4]==desc[1])
            elif k>=16:
                require(h[mask.bit_length()-1]>0)
        cost += 1+len(desc)+width(size(sum(h),desc))
        start = j
    require(start==len(points)-1 and cost==potentials[-1])
    return cost


def plan(x, step, stats):
    points = boundaries(len(x),step)
    potentials, parent = [0], [None]
    for j,b in enumerate(points[1:],1):
        options = []
        for i in edges(points,j):
            c,d = best(counts(x[points[i]:b]),stats)
            options.append((potentials[i]+c,i,d))
        cost,i,d = min(options)
        potentials.append(cost)
        parent.append((i,d))
        stats['checked_edges'] += len(options)
    path = []
    j = len(points)-1
    while j:
        i,d = parent[j]
        path.append((j,d))
        j = i
    path.reverse()
    verify(x,step,potentials,path)
    return potentials,path


def encode(x, native, result):
    potentials,path = result
    points = boundaries(len(x),4 if native else 32)
    out = bytearray([83,int(native)])
    start = 0
    for j,d in path:
        y = x[start:points[j]]
        out.append(len(y))
        out.extend(d)
        digits = b''.join(DIGITS[b] for b in y)
        rank = walk(len(digits),d,digits)
        out.extend(rank.to_bytes(width(size(len(digits),d)),'little'))
        start = points[j]
    require(len(out)==2+potentials[-1])
    return bytes(out)


def decode(packet,n):
    require(n>0 and packet[:2] in (b'S\0',b'S\1'))
    native = packet[1]
    length = (n+32767)//32768 if native else n
    out = bytearray()
    p = 2
    while len(out)<length:
        require(p+2<=len(packet))
        count,k = packet[p:p+2]
        require(1<=count<=min(64,length-len(out)))
        p += 1
        end = p+(4 if k==HIST else 2 if k>=36 else 1)
        require(end<=len(packet))
        desc = packet[p:end]
        p = end+width(size(4*count,desc))
        require(p<=len(packet))
        digits = walk(4*count,desc,rank=int.from_bytes(packet[end:p],'little'))
        out.extend(a+4*b+16*c+64*d for a,b,c,d in zip(*[iter(digits)]*4))
    if native:
        header = packet[p:p+25]
        require(len(packet)-p>=30 and header[:4] in NATIVE and
                int.from_bytes(header[4:8],'little')==n and
                header[12:14]==b'\x08\x07' and header[24]==4)
        return header+bytes(out)+packet[p+25:]
    require(p==len(packet))
    return bytes(out)


def choose(data,prior,stats,frame):
    n = len(data)
    stats['prior_bytes'] += frame+len(prior)
    result = prior
    raw = plan(data,32,stats)
    stats['raw_member_bytes'] += 2+raw[0][-1]
    if 2+raw[0][-1]<len(result):
        result = encode(data,False,raw)
        require(decode(result,n)==data)
    native = unwrap(prior,n) if prior[:2] in (b'Y\2',b'Y\3') else prior
    if native[:4] in NATIVE and native[12:14]==b'\x08\x07' and native[24:25]==b'\4':
        end = 25+(n+32767)//32768
        x = native[25:end]
        packet = encode(x,True,plan(x,4,stats))
        stats['guidance_bytes'] += len(x)
        stats['replacement_bytes'] += len(packet)
        trial = packet+native[:25]+native[end:]
        require(decode(trial,n)==native)
        if len(trial)<len(result):
            result = trial
            stats['guidance_wins'] += 1
    stats['selected_bytes'] += frame+len(result)
    stats['wins'] += int(result is not prior)
    return result
