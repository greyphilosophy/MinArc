"""Replay Calgary whitespace and compute the admissible final interval."""
from struct import iter_unpack
from hashlib import sha256


def replay(raw, events, widths, side):
    if sha256(events).hexdigest() != 'b08b0d967cb7df31f71ab0140ab5755e7aecd02bda3d1c8ed01ec3a9e7db9e1b':
        raise ValueError('events')
    starts = [111261,880032,2238715,2291876,1593288]
    span, prev, n = 2**32-1, -1, 0
    code = int.from_bytes(side[:5], 'big')
    pos = 5
    for f, l, p, c, d, y in iter_unpack('<6I', events):
        if l == 2**32-1:
            continue
        if prev != f:
            counts = [[1,1] for _ in range(2048)]
            prev = f
        if raw[d] != (10 if y else 32) or raw[d+1] != c:
            raise ValueError('target')
        j = d
        left = right = 0
        while j > starts[f] and raw[j-1] != 10:
            j -= 1
            left += 1 if f else widths[raw[j]]
        j = d+1
        while raw[j] > 32:
            right += 1 if f else widths[raw[j]]
            j += 1
        key = 2*((p-97)//3)+(c<97) if f<2 else 0
        bucket = min(63,(left+right*10//16+5)//13) if not f else (
            min(100,left+right*(2 if f==1 else 4)//4)//(5 if f==1 else 3))
        a = counts[bucket*32+key]
        unit = span//sum(a)
        if not unit or (code >= unit*a[0]) != bool(y):
            raise ValueError(('decision',n,pos))
        code -= unit*a[0]*y
        span = unit*a[y]
        a[y] += 2 if f==1 else 5
        while span < 1<<24:
            code = code*256+side[pos]
            pos += 1
            span *= 256
        n += 1
    if (pos,n) != (4573,248986) or not 0 <= code < span:
        raise ValueError((pos,n,code,span))
    lo = int.from_bytes(side[-4:],'big')-code
    return max(0,lo), min(2**32-1,lo+span-1)
