"""Screen loss-heavy cached prediction regions. NumPy is analysis-only."""
import json
import time
import hashlib
import resource
from pathlib import Path
import sys

start = time.perf_counter()
import numpy as np
from optimization import steiner

raw = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest()!='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124':
    raise ValueError('expected Calgary stream')
group = raw[:1490944]+raw[1593344:2373632]+raw[2887496:]
trace = Path(sys.argv[2])
events = np.memmap(trace,dtype='<u4',mode='r')
if len(events)!=8*len(group):
    raise ValueError('trace length')
rows = []
for pos in range(0,len(group),65536):
    block = events[pos*8:(pos+65536)*8]
    y = (block>>31).astype('u1')
    if np.packbits(y).tobytes()!=group[pos:pos+65536]:
        raise ValueError('label mismatch')
    q = block&65535
    bits = float(-np.log2(np.where(y,q,65536-q)/65536).sum())
    rows.append((bits,pos))
trials = []
for bits,pos in sorted(rows,reverse=True)[:4]:
    page = group[pos:pos+65536]
    body,row = steiner.solve(page)
    if steiner.read(body,len(page))!=page:
        raise ValueError('screen failed')
    trials.append(dict(offset=pos,bits=bits,**row))
print(json.dumps(dict(labels=len(events),trace=hashlib.sha256(trace.read_bytes()).hexdigest(),
                      trials=trials,cpu=time.process_time(),wall=time.perf_counter()-start,
                      peak_kib=resource.getrusage(0).ru_maxrss)))
