"""Independent full packet rebuilds and round trips for the CPU reference."""
from math import comb
import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
import zlib
from optimization import gpu
from minarc import HEADER, FRAME, recover


def bound(row):
    n=sum(row)
    # Distribute each symbol across blocks, preserving its exact total.
    chunks=1+n//8192
    floor=0
    for j in range(chunks):
        value=1
        seen=0
        for c in row:
            k=(c+j)//chunks
            if k:
                value*=comb(seen+k,k)
                seen+=k
        floor+=value.bit_length()-1
    return floor


def benchmark(path):
    start = time.monotonic()
    cpu = time.process_time()
    raw = path.read_bytes()
    if not 0<len(raw)<=8<<20:
        raise ValueError('expected a nonempty single 8 MiB chunk or smaller')
    digest = hashlib.sha256(raw).digest()
    counts = gpu.histogram(raw)
    floor_bits = sum(bound(r) for r in counts)
    rows = []
    for step,probs in gpu.train(None,None,counts,4096):
        model,ideal,active = gpu.fit(counts,probs)
        stream = gpu.code(gpu.parse_model(model),raw)
        packet = gpu.PREFIX.pack(gpu.TAG,len(model),zlib.crc32(raw))+model+stream
        archive = (HEADER.pack(b'MNAE',len(raw),8<<20,digest)+
                   FRAME.pack(len(raw),len(packet),hashlib.sha256(packet).digest())+packet)
        with tempfile.TemporaryDirectory() as td:
            w=Path(td)
            (w/'archive').write_bytes(archive)
            recover(w/'archive',w/'out',w,[])
            if (w/'out').read_bytes()!=raw:
                raise ValueError('recovery failed')
        rows.append(dict(step=step,active=active,ideal_bits=ideal,model=len(model),
                         stream=len(stream),total=len(archive),exact=True,
                         sha=hashlib.sha256(archive).hexdigest()))
    return dict(input_sha=digest.hex(),floor_bits=floor_bits,rows=rows,wall=time.monotonic()-start,
                cpu=time.process_time()-cpu,peak_kib=resource.getrusage(0).ru_maxrss)


if __name__=='__main__':
    print(json.dumps(benchmark(Path(sys.argv[1])),indent=2))
