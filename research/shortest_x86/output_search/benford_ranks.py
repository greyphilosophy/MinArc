"""Diagnostic rank screen. No stream here is priced as a standalone program."""
from collections import Counter
import json
import math
from pathlib import Path
import sys


def streams(data):
    """Positive ranks. Statistics are updated only after each observation."""
    hist = {s:Counter() for s in ('literal','delta','recurrence','run','frequency','word_gap')}
    last, counts, words = {}, Counter(), {}
    prev, length, word = 0, 0, bytearray()
    for i,b in enumerate(data):
        hist['literal'][b+1] += 1
        hist['delta'][abs(b-prev)+1] += 1
        if b in last:
            hist['recurrence'][i-last[b]] += 1
        last[b] = i
        if b!=prev and length:
            hist['run'][length] += 1
            length = 0
        length += 1
        prev = b
        if 97 <= (b|32) <= 122:
            word.append(b|32)
        if (not 97 <= (b|32) <= 122 or i+1==len(data)) and word:
            w = bytes(word)
            hist['frequency'][counts[w]+1] += 1
            if w in words:
                hist['word_gap'][i-words[w]] += 1
            counts[w] += 1
            words[w] = i
            word.clear()
    if length:
        hist['run'][length] += 1
    return hist


def cost(hist, limit, radices):
    # Equal probability per bucket, logarithmic conditional density.
    bounds = [1]
    while bounds[-1]<=limit:
        radix = radices[(len(bounds)-1)%len(radices)]
        if radix<2:
            raise ValueError('invalid base')
        bounds.append(min(limit+1,bounds[-1]*radix))
    from bisect import bisect_right
    widths = [math.log(hi/lo) for lo,hi in zip(bounds,bounds[1:])]
    return math.fsum(n*math.log2(len(widths)*widths[bisect_right(bounds,v)-1]/math.log1p(1/v))
                     for v,n in hist.items())


def screen(data):
    result = {}
    for name,h in streams(data).items():
        if not h:
            continue
        limit = 256 if name in ('literal','delta') else len(data)
        bases = [(b,) for b in range(2,66)]
        fixed = [cost(h,limit,b) for b in bases]
        best = min(fixed)
        mix = best+6-math.log2(math.fsum(2**(best-x) for x in fixed))
        menu = bases+[(2,10),(10,2),(3,16),(16,3),(max(2,h.most_common(1)[0][0]),256)]
        bits,b = min((cost(h,limit,b),b) for b in menu)
        result[name] = dict(events=h.total(),limit=limit,base=b,bits=bits,
                            best_fixed=best,ideal_mix64=mix,uniform=h.total()*math.log2(limit))
    return result


if __name__=='__main__':
    print(json.dumps(screen(Path(sys.argv[1]).read_bytes()),indent=2))
