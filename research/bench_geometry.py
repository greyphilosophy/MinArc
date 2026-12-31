"""Reprice the complete ordinary group against a pinned controller benchmark."""
import json
from pathlib import Path
import resource
import struct
import subprocess
import sys
import time
from unittest.mock import patch

import minarc as m
from benchmark_controller import sha, cpu

GROUP = struct.Struct('<BBII')


def pinned(root, name):
    raw = (root/name).read_bytes()
    trace = root/(name+'.events')
    folder = root/(name+'-fit')
    controls = json.loads((m.ROOT/'evidence/controller.json').read_text())['results']
    old, = (row for row in controls if row['source']==name)
    grad = json.loads((m.ROOT/'evidence/decoded-gradient.json').read_text())
    checksum = grad['corpora'][name]['challenger']['trace_sha256']
    assert sha(raw)==old['raw_sha256'] and m.digest(trace)==checksum
    wire = (folder/'wire').read_bytes()
    assert len(wire)==old['bytes'] and sha(wire)==old['archive_sha256']
    packet = wire[88:]
    assert sha(packet)==old['member_sha256']['images']
    assert packet[:4]==b'JX01'
    pos = 13+8*packet[12]
    start = 0
    ordinary = bytearray()
    specialized = []
    for i in range(packet[12]):
        n,w = struct.unpack_from('<II',packet,13+8*i)
        if w:
            route,mode,length,size = GROUP.unpack_from(packet,pos)
            assert n==length
            specialized.append(dict(width=w,route=route,mode=mode,raw=n,bytes=size))
            pos += GROUP.size+size
        else:
            ordinary.extend(raw[start:start+n])
        start += n
    route,mode,n,size = GROUP.unpack_from(packet,pos)
    assert (start,route,mode,n,pos+10+size)==(len(raw),0,17,len(ordinary),len(packet))
    assert trace.stat().st_size==n*32
    # All bits, including the final partial buffer. NumPy is audit-only.
    import numpy as np
    v = np.memmap(trace,dtype='<u4',mode='r')
    for i in range(0,len(v),1<<19):
        block = v[i:i+(1<<19)]
        assert np.all(block&65535)
        assert np.packbits((block>>31).astype('u1')).tobytes()==ordinary[i//8:(i+len(block))//8]
    return raw,trace,checksum,old,packet[:pos],specialized,n,packet[pos+10:]


def stage(root,name,reuse=False):
    if not __debug__:
        raise RuntimeError('enable assertions')
    start,wall = cpu(),time.monotonic()
    raw,trace,digest,old,prefix,groups,n,seed = pinned(root,name)
    out = root/(name+'-new')
    out.mkdir()
    check = dict(cpu=cpu()-start,wall=time.monotonic()-wall,
                 peak_kib=resource.getrusage(0).ru_maxrss)
    blob = root/(name+'.candidates')
    log = root/(name+'.log')
    replay_start, replay_cpu = time.monotonic(), cpu()
    if not reuse:
        with blob.open('wb') as f, log.open('wb') as err:
            subprocess.run([root/'replay',trace,*map(str,seed[:6])],stdout=f,stderr=err,check=True)
    replay_wall, full_cpu = time.monotonic()-replay_start, cpu()-replay_cpu
    if reuse:
        replay_wall, full_cpu = map(float,(root/(name+'.timing')).read_text().split())
    lines = log.read_text().splitlines()
    totals = lines[-1].split()
    assert totals[0]=='cpu_s' and totals[2]=='rss_KiB'
    timing = dict(cpu=full_cpu,native_cpu=float(totals[1]),peak_kib=int(totals[3]),
                  wall=replay_wall)
    t,w = cpu(),time.monotonic()
    ledger = []
    best = (17,seed)
    with blob.open('rb') as f:
        for line in lines:
            if line.startswith('geometry_pool '):
                _,count,loss,near = line.split()
                pool = dict(distinct=int(count),best_estimate_bits=float(loss),near_bits=float(near))
                continue
            if not line.startswith('geometry '):
                continue
            _,family,mode,desc,body,*rates = line.split()
            mode,desc,body = map(int,[mode,desc,body])
            assert struct.unpack('<BI',f.read(5))==(mode,desc+body)
            packet = f.read(desc+body)
            assert len(packet)==desc+body
            if family=='seed':
                assert bytes(map(int,rates))==seed[:6] and packet[desc:]==seed[6:]
            ledger.append(dict(family=family,rates=list(map(int,rates)),mode=mode,
                               description=packet[:desc].hex(),side=desc,body=body,
                               packet=len(packet),sha256=sha(packet)))
            if len(packet)<len(best[1]):
                best = mode,packet
        assert f.read()==b'' and ledger[0]['family']=='seed'
    mode,packet = best
    member = prefix+GROUP.pack(0,mode,n,len(packet))+packet
    stats = {}
    wire = out/'selected'
    def cached(data,temp):
        assert data==raw
        return member
    with patch.object(m,'member',side_effect=cached):
        m.pack(root/name,wire,out,8*m.MIB,(),stats=stats,automatic=True)
    selected = wire.read_bytes()
    assert selected[88:]==member
    assert stats['auto']['controller'][0]['cut']=='shallow_floor'
    assert stats['auto']['controller'][0]['lower']>=len(member)
    assert len(selected)==min([old['bytes']]+[88+len(prefix)+10+r['packet'] for r in ledger])
    fixed = 88+len(prefix)+10
    overhead = dict(header=48,frame=40,regional=fixed-88-sum(g['bytes'] for g in groups),
                    specialized=groups,fixed=fixed)
    winner = next((r for r in ledger if r['sha256']==sha(packet)),None)
    if winner is None:
        assert packet==seed
        winner = dict(mode=17,side=6,body=len(seed)-6,packet=len(seed),family='incumbent')
    report = dict(source=name,input_bytes=len(raw),raw_sha256=sha(raw),trace_sha256=digest,
                  events=n*8,labels_exact=True,prior=old['bytes'],prior_rates=list(seed[:6]),
                  prior_packet=len(seed),bytes=len(selected),archive_sha256=sha(selected),
                  offers={**old['offers'],'geometry':len(member)},splice_min=old['splice_min'],
                  overhead=overhead,ledger=ledger,pool=pool,winner=winner,auto=stats['auto'],
                  cached=old['native_stages'],prior_cpu=old['prior_cpu'],trace_audit=check,
                  fit=timing,frame=dict(cpu=cpu()-t,wall=time.monotonic()-w,
                                      peak_kib=resource.getrusage(0).ru_maxrss))
    report['encode_cpu']=report['prior_cpu']+timing['cpu']+report['frame']['cpu']
    (out/'encode.json').write_text(json.dumps(report,indent=2)+'\n')
    print(name,len(selected),winner,flush=True)
    t,w = cpu(),time.monotonic()
    recovered = out/'recovered'
    with (out/'decode.log').open('wb') as f:
        subprocess.run([sys.executable,m.ROOT/'minarc.py','decompress',wire,recovered,'-j1'],
                       stdout=f,stderr=f,check=True)
    report['decode']=dict(cpu=cpu()-t,wall=time.monotonic()-w,
                          peak_kib=resource.getrusage(-1).ru_maxrss)
    t,w = cpu(),time.monotonic()
    decoded = recovered.read_bytes()
    assert decoded==raw
    report.update(exact=True,decoded_sha256=sha(decoded),compare_cpu=cpu()-t,
                  compare_wall=time.monotonic()-w)
    (out/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    print(name,'exact',report['decode'],flush=True)


if __name__=='__main__':
    stage(Path(sys.argv[1]).resolve(),sys.argv[2],'--reuse' in sys.argv)
