"""Staged one-chunk benchmark. Replay the shared training trajectory once."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import time

import minarc as m
from research.bench_joint import measured


def capture(d, name):
    # Use a copy in the experiment directory. Only the instrumented build
    # writes the side file. Input must be a single ordinary-containing chunk.
    metrics = measured([d/'capture','c',d/name],d/(name+'.packet'))
    (d/(name+'.json')).write_text(json.dumps(metrics))


def replay(d, name):
    src = d/name
    trial = d/(name+'-final')
    trial.mkdir()
    trace = d/(name+'.events')
    enc = json.loads((d/(name+'.json')).read_text())
    result = trial/'model'
    timing = measured([d/'replay',trace], result)
    t = time.process_time()
    raw = src.read_bytes()
    base = (d/(name+'.packet')).read_bytes()
    assert base[:4] == b'JX01' and len(raw) <= 8*m.MIB
    spans = [struct.unpack_from('<II',base,13+8*j) for j in range(base[12])]
    off = 13+8*len(spans)
    for _,w in spans:
        if w:
            off += 10+struct.unpack_from('<I',base,off+6)[0]
    ordinary = b''
    start = 0
    for length,w in spans:
        if not w:
            ordinary += raw[start:start+length]
        start += length
    assert start == len(raw) and len(ordinary)*32 == trace.stat().st_size
    assert base[off] == 0 and base[off+1] in (8,15)
    mode8 = (d/(name+'.events.mode8')).read_bytes()
    prior = json.loads((m.ROOT/'evidence/general-weights.json').read_text())['corpora'][name]
    def frame(packet):
        return (m.HEADER.pack(m.MAGIC,len(raw),8*m.MIB,hashlib.sha256(raw).digest())+
                m.FRAME.pack(len(raw),len(packet),hashlib.sha256(packet).digest())+packet)
    def replace(mode,blob):
        return base[:off]+struct.pack('<BBII',0,mode,len(ordinary),len(blob))+blob
    assert hashlib.sha256(frame(replace(8,mode8))).hexdigest()==prior['selected_sha256']
    candidate = result.read_bytes()
    win = len(candidate)-1 < len(base)-off-10
    packet = replace(candidate[0],candidate[1:]) if win else base
    wire = trial/'wire'
    wire.write_bytes(frame(packet))
    (trial/'packet').write_bytes(packet)
    framing = time.process_time()-t
    out = trial/'decoded'
    dec = measured([sys.executable,m.ROOT/'minarc.py','decompress',wire,out,'-j1'],trial/'decoder')
    t = time.process_time()
    if out.read_bytes()!=raw:
        raise ValueError('reconstruction mismatch')
    compare = time.process_time()-t
    earlier = (d/(name+'.log')).read_text().splitlines()
    lines = (trial/'model.log').read_text().splitlines()
    bounds = [line for line in lines if line.startswith('bound ')]
    assert len(bounds)==512
    (trial/'bounds.txt').write_text('\n'.join(bounds)+'\n')
    end = max(j for j,line in enumerate(earlier) if line.startswith('winner '))
    winner = f'winner 0 {packet[off+1]} {len(packet)-off-10}'
    ledger = earlier[:end]+[s for s in lines if not s.startswith('bound ')]+[winner]
    report = dict(raw_sha256=m.digest(src),archive_sha256=m.digest(wire),
                  prior_regional_bytes=88+len(base),bytes=wire.stat().st_size,
                  capture=enc,replay=timing,encode=dict(cpu=enc['cpu']+timing['cpu'],
                  wall=enc['wall']+timing['wall'],peak_kib=max(enc['peak_kib'],timing['peak_kib'])),
                  frame_cpu=framing,decode=dec,compare_cpu=compare,exact=True,ledger=ledger)
    (trial/'trial.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    {'capture':capture,'replay':replay}[sys.argv[1]](Path(sys.argv[2]),sys.argv[3])
