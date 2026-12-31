"""Offline teacher comparison restricted to exactly aligned object files."""
from pathlib import Path
import json
import sys
import tempfile
import resource

import numpy as np
from discover import HERE, calgary, clock, digest, elapsed, encode, flags

FORECAST='27c5abe94d560253e68dff5ee5fb05c9417c68e643a57085fc272de797ff4da1'


def compare(folder, forecast, key, *, definitions=None):
    start=clock()
    data=calgary(folder)
    if digest(forecast.read_bytes())!=FORECAST:
        raise ValueError('teacher')
    events=np.memmap(forecast,dtype='<u4',mode='r')
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        defs=definitions if definitions is not None else flags(key) if key else ['-DRATE=13']
        packet=encode(work,data,defs+['-DTRACE'])
        scores=np.fromfile(work/'trace',dtype='<u2')
    if len(scores)!=8*len(data):
        raise ValueError('trace length')
    offset=0
    rows=[]
    for line in (HERE.parents[1]/'calgary.sha256').read_text().splitlines():
        name=line.split()[1]
        part=(folder/name).read_bytes()
        if name in ('obj1','obj2'):
            fid=10 if name=='obj1' else 11
            subset=events[((events>>16)&255)==fid][8:]
            y=subset>>24
            if not np.array_equal(y,np.unpackbits(np.frombuffer(part,dtype='u1'))):
                raise ValueError('alignment')
            t=((subset&65535)+0.5)/32768
            s=scores[offset:offset+len(y)]/4096.
            loss=lambda p: float(-np.log2(np.where(y,p,1-p)).sum()/8)
            rows.append(dict(file=name,bits=len(y),teacher=loss(t),student=loss(s)))
        offset+=8*len(part)
    return dict(key=key,packet=len(packet),rows=rows,teacher=FORECAST,total=elapsed(start),
                peak=[resource.getrusage(i).ru_maxrss for i in (0,-1)])


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(sys.argv[3])),indent=2))
