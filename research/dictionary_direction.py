"""Screen prefix matches on the ordinary-group Calgary calibration trace."""
import hashlib
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np


def screen(folder):
    start, wall = time.process_time(), time.perf_counter()
    raw = (folder/'Calgary').read_bytes()
    group = raw[:1490944]+raw[1593344:2373632]+raw[2887496:]
    e = np.memmap(folder/'Calgary.events', mode='r', dtype='<u4').reshape(-1,8)
    digest = hashlib.sha256(e).hexdigest()
    if digest != 'fd88c93a138cb610666d7cfac6a7125346145646a224f47758b369143f5751d7':
        raise ValueError('wrong trace')
    actual = np.frombuffer(group,dtype='u1')
    hint = np.zeros_like(actual)
    valid = np.zeros(len(group),dtype=bool)
    last = {}
    for i in range(4,len(group)):
        expired = i-32769
        if expired>=4:
            old = group[expired-4:expired]
            if last.get(old)==expired:
                del last[old]
        key = group[i-4:i]
        j = last.get(key)
        if j is not None:
            hint[i] = group[j]
            valid[i] = True
        last[key] = i
    grid = [0,1,4,16,64,128]
    def score(lo,hi):
        gains = dict.fromkeys(grid,0.)
        active = 0
        slope = 0.
        for a in range(lo,hi,65536):
            s = slice(a,min(a+65536,hi))
            labels = e[s]>>31
            if not np.array_equal(np.packbits(labels),actual[s]):
                raise ValueError('label mismatch')
            for col in range(8):
                shift = 7-col
                # Retire a hint after its first wrong bit.
                mask = valid[s] & (((hint[s]^actual[s])>>(shift+1))==0)
                y = labels[mask,col]
                q = (e[s][mask,col]&65535).astype('i8')
                p = np.where(y,q,65536-q)
                if np.any(p==0):
                    raise ValueError('invalid forecast')
                right = (((hint[s][mask]>>shift)&1)==y).astype('i8')
                active += len(p)
                slope += float(np.sum(65536*right/p-1))
                for k in grid[1:]:
                    new = np.clip((p*(256-k)+k*65536*right+128)//256,1,65535)
                    gains[k] += float(np.log2(new/p).sum())/8
        return dict(active_bits=active, slope_bytes=float(slope/(8*np.log(2))), gross_bytes=gains)
    mid = len(group)//2
    train = score(0,mid)
    k = max(grid,key=lambda x:train['gross_bytes'][x]-int(x!=0))
    test = score(mid,len(group))
    return dict(trace=digest,events=e.size,train=train,k_over_256=k,test=test,
                held_out_after_selector=test['gross_bytes'][k]-int(k!=0),
                cpu=time.process_time()-start,wall=time.perf_counter()-wall,
                peak_kib=resource.getrusage(0).ru_maxrss)


if __name__=='__main__':
    print(json.dumps(screen(Path(sys.argv[1])),indent=2))
