"""Aligned loss on the identified segment only, with no teacher dependency."""
import json
import math
from pathlib import Path
import resource
import struct
import sys
import tempfile

from sequence_search import calgary, clock, definitions, digest, elapsed, encode, region


def measure(folder,definitions=definitions,ledger='sequence.json', challengers=False):
    start=clock()
    data=calgary(folder)
    report=json.loads(Path(__file__).with_name(ledger).read_text())
    offset,size=region(data)
    if data[offset:offset+size]!=(folder/'obj2').read_bytes():
        raise ValueError('segment')
    row=min(report['rows'][1 if challengers else 0:],key=lambda r:r['bytes'])
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        packet=encode(work,data,definitions(row['plan'],offset,size)+['-DTRACE'])
        if len(packet)!=row['packet'] or digest(data)!=report['target']:
            raise ValueError('diagnostic mismatch')
        with (work/'trace').open('rb') as f:
            f.seek(offset*16)
            loss=0.
            for byte in data[offset:offset+size]:
                for k,p in enumerate(struct.unpack('<8H',f.read(16))):
                    loss-=math.log2((p if byte&(128>>k) else 4096-p)/4096)
    return dict(plan=row['plan'],ideal_bytes=loss/8,total=elapsed(start),
                peak=[resource.getrusage(i).ru_maxrss for i in (0,-1)])


if __name__=='__main__':
    print(json.dumps(measure(Path(sys.argv[1])),indent=2))
