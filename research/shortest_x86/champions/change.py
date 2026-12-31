"""Recover the Parsons loss monitor, and run it on a different model's forecasts."""
from ..sharing import run as r
from ..sharing.experts import synthesize
from pathlib import Path
from math import log2
import json
import struct
import sys

SOURCE='2bb734dde4ceae1eef4c047c9a817f7c0a555c7b036b6ca26b4b3a7461facb60'


def inspect(path):
    data=path.read_bytes()
    r.check(r.sha256(data).hexdigest()==SOURCE)
    for token in (b'4096', b'1.85', b'.96875', b'.03125', b'.998046875', b'.001953125'):
        r.check(token in data)
    return json.loads((r.X/'inclusion.json').read_text())['graph']['profiles']


def monitor(losses, threshold=1.85):
    fast=slow=2.
    cooldown=4096
    for i,loss in enumerate(losses):
        fast=fast*.96875+loss*.03125
        slow=slow*.998046875+loss*.001953125
        if cooldown:
            cooldown-=1
        elif fast>slow+threshold:
            yield i
            slow=fast
            cooldown=4096


def losses(records):
    bits=0
    for j,(p,file,y) in enumerate(struct.iter_unpack('<HBB',records)):
        r.check(p<32768 and y<2)
        bits-=log2(max((p if y else 32768-p)/32768,1.e-5))
        if j%8==7:
            yield bits
            bits=0


def compare(w,corpus,control,cache,parsons):
    t=r.clock()
    profiles=inspect(parsons)
    w.mkdir()
    r.setup(w,cache,control,corpus)
    r.measure(w,cache,synthesize('control'),r.N)
    raw=(w/'forecast').read_bytes()
    sha=r.sha256(raw).hexdigest()
    r.check(sha=='020066765964a210a07a667b350a0733a27eac9a107efb09a465c1b79752c0d6')
    summary=[]
    start=0
    for i in range(0,len(raw),32):
        if raw[i+2]!=raw[start+2]:
            summary.append((start,i))
            start=i
    summary.append((start,len(raw)))
    report=[]
    for start,end in summary:
        lane=raw[start+2]
        part=raw[start:end]
        events=list(monitor(losses(part)))
        report.append(dict(file=lane,bytes=len(part)//32,bits=sum(losses(part)),
                           triggers=len(events),positions=events))
    (w/'change.json').write_text(json.dumps(dict(source=SOURCE,profiles=profiles,
        trace=sha,lanes=report,cost=r.elapsed(t)),indent=2)+'\n')


if __name__=='__main__':
    compare(*(Path(x).resolve() for x in sys.argv[1:]))
