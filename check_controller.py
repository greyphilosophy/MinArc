"""Independent exhaustive depth-one pricing. No sampling, caches or beam."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

start = time.perf_counter()
from optimization import transforms as tr


def price(x):
    n = len(x)
    best = n
    for k in range(8):
        high = len(x.translate(None,bytes(range(1<<k))))
        extra = min((n+7)//8+high,2+3*high) if high else 0
        best = min(best,(n*k+7)//8+extra)
    return best


def verify(src, result):
    data = src.read_bytes()
    assert hashlib.sha256(data).hexdigest()==result['raw_sha256']
    paths = [b'']+[bytes([op]) for op in range(22)]
    packet = bytearray(b'V')
    pages = 0
    for pos in range(0,len(data),4096):
        page = data[pos:pos+4096]
        choices = []
        for p in paths:
            x = tr.run(page,p)
            choices.append((1+len(p)+price(x),p,x))
        size, program, transformed = min(choices)
        record = tr.record(transformed,program)
        assert len(record)==size
        packet.extend(record)
        pages += 1
    assert tr.decode(packet,len(data))==data
    assert len(packet)>=result['auto']['controller'][0]['lower']
    # Check every legal prefix length independently of splice.plan.
    seen = set()
    minimum = len(data)+7
    for cut,b in enumerate(data,1):
        seen.add(b)
        k = len(seen)
        if k>128:
            break
        minimum = min(minimum,6+k+(cut*(k-1).bit_length()+7)//8+len(data)-cut)
    assert minimum==result['splice_min']
    assert result['bytes']==88+min(minimum,len(packet),*result['offers'].values())
    return dict(pages=pages,choices=pages*len(paths),shallow_member=len(packet),
                shallow_sha256=hashlib.sha256(packet).hexdigest(),replayed=True,
                cpu=time.process_time(),wall=time.perf_counter()-start,
                peak_kib=resource.getrusage(0).ru_maxrss)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    print(json.dumps(verify(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()))))
