"""Stage mode 17 against the verified one-chunk mode 16 winners."""
from pathlib import Path
import json
import struct
import sys
import time
import hashlib

import minarc as m
from research.bench_joint import measured


def fit(d,n):
    metrics = measured([d/'replay',d/(n+'.events')],d/(n+'.model'))
    (d/(n+'.json')).write_text(json.dumps(metrics))


def decode(d,n,previous):
    out=d/(n+'-final')
    out.mkdir()
    start=time.process_time()
    row=json.loads((m.ROOT/'evidence/arithmetic-fit.json').read_text())['corpora'][n]
    prior=row['challenger']
    trace=d/(n+'.events')
    assert m.digest(trace)==row['trace_sha256']
    assert m.digest(d/n)==prior['raw_sha256']
    old=previous/(n+'-final')/'wire'
    assert m.digest(old)==row['selected_sha256']
    base=old.read_bytes()[88:]
    size=row['streams'][-1]
    off=len(base)-size-10
    assert struct.unpack_from('<BBII',base,off)==(0,16,trace.stat().st_size//32,size)
    offer=(d/(n+'.model')).read_bytes()
    timings=json.loads((d/(n+'.json')).read_text())
    extra=(d/(n+'.log')).read_text().splitlines()
    assert offer[0]==17 and len(offer)-1==min(int(s.split()[3]) for s in extra if s.startswith('price '))
    packet=base
    if len(offer)-1<=size:
        packet=base[:off]+struct.pack('<BBII',0,17,trace.stat().st_size//32,len(offer)-1)+offer[1:]
    raw=(d/n).read_bytes()
    wire=out/'wire'
    wire.write_bytes(m.HEADER.pack(m.MAGIC,len(raw),8*m.MIB,hashlib.sha256(raw).digest())+
                     m.FRAME.pack(len(raw),len(packet),hashlib.sha256(packet).digest())+packet)
    (out/'packet').write_bytes(packet)
    earlier=prior['ledger']
    pos=next(i for i,s in enumerate(earlier) if s.startswith('direction '))
    ledger=earlier[:pos]+extra+earlier[pos:-1]+[f'winner 0 {packet[off+1]} {len(packet)-off-10}']
    frame=time.process_time()-start
    decoded=out/'decoded'
    dec=measured([sys.executable,m.ROOT/'minarc.py','decompress',wire,decoded,'-j1'],out/'decoder')
    start=time.process_time()
    if decoded.read_bytes()!=raw: raise ValueError('byte mismatch')
    compare=time.process_time()-start
    combined={k:prior['encode'][k]+timings[k] for k in ('cpu','wall')}
    combined['peak_kib']=max(prior['encode']['peak_kib'],timings['peak_kib'])
    report=dict(raw_sha256=m.digest(d/n),archive_sha256=m.digest(wire),bytes=wire.stat().st_size,
                prior_bytes=prior['bytes'],prior_encode=prior['encode'],gradient=timings,
                encode=combined,frame_cpu=frame+prior['frame_cpu'],new_frame_cpu=frame,
                decode=dec,compare_cpu=compare,exact=True,ledger=ledger,
                trace_sha256=row['trace_sha256'])
    (out/'trial.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    d,n=Path(sys.argv[2]),sys.argv[3]
    if sys.argv[1]=='fit': fit(d,n)
    else: decode(d,n,Path(sys.argv[4]))
