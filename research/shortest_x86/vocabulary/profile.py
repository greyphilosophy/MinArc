"""Capacity diagnostics using the same transformed bytes as Followers."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from ..suffix.screen import signals
from ..suffix.models import r


def tokens(path):
    signals(path)
    # Each byte uses eight records with 16 little-endian uint16
    # values per bit. Collect text lanes in the decoder's original order.
    stream = bytearray()
    with path.open('rb') as f:
        while raw := f.read(256*32768):
            stream.extend(sum((raw[i+32*b]&1) << (7-b) for b in range(8))
                          for i in range(0,len(raw),256) if raw[i+13]<10)
    return [m[0] for m in re.finditer(rb'[a-zA-Z\x80-\xff]+',
                                     bytes(stream)) if m.end()<len(stream) and len(m[0])<=24]


def hits(words,n,credit):
    slots = [None]*n
    counts = {}
    cursor = total = 0
    for word in words:
        if word in counts:
            counts[word] += 1
            total += 1
            continue
        while credit and counts.get(slots[cursor],0):
            counts[slots[cursor]] //= 2
            cursor = (cursor+1)%n
        counts.pop(slots[cursor],None)
        counts[word] = 0
        slots[cursor] = word
        cursor = (cursor+1)%n
    return total


def profile(path):
    start = r.clock()
    words = tokens(path)
    counts = Counter(words)
    sizes = (512,2048,4096,8192,16384,32768,len(counts))
    return dict(tokens=len(words),distinct=len(counts),once=sum(n==1 for n in counts.values()),
                rows=[[size, sum(n for _,n in counts.most_common(size)),
                       hits(words,size,False),hits(words,size,True)] for size in sizes],
                cost=r.elapsed(start))


if __name__ == '__main__':
    print(json.dumps(profile(Path(sys.argv[1])),indent=2))
