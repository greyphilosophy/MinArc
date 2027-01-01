"""Count causal run contexts in the transformed, MSB-first neural stream."""
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from .experiment import MODES, base


def band(n, a, b):
    edge, i = a, 0
    while n>=edge:
        i+=1
        edge*=b if i%2 else a
    return i


def profile(trace):
    if sha256(trace).hexdigest()!=base.PIN:
        raise ValueError('unexpected trace')
    # All eight prefix opportunities are counted for an exact copy.
    # A mismatch includes the first differing bit, then closes the gate.
    prev, length, longest = 0, 0, 0
    counts, copies, opportunities = Counter(), Counter(), Counter()
    for i in range(0,len(trace),32):
        c=0
        for bit in trace[i+3:i+32:4]:
            c=2*c+bit
        if length:
            counts[length]+=1
            copies[length]+=int(prev==c)
            opportunities[length]+=min(8,9-(prev^c).bit_length())
        length=length+1 if prev==c else 1
        prev=c
        longest=max(longest,length)
    result={}
    for a,b,_,_ in MODES:
        groups={}
        for n in sorted(counts):
            row=groups.setdefault(str(band(n,a,b)),[0,0,0])
            row[0]+=counts[n]
            row[1]+=copies[n]
            row[2]+=opportunities[n]
        result[f'{a}/{b}']=groups
    return dict(longest=longest,groups=result)


if __name__=='__main__':
    print(json.dumps(profile(Path(sys.argv[1]).read_bytes()),indent=2))
