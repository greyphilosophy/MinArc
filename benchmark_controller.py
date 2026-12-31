"""Replay cached General member offers and run the real packer and decoder."""
import hashlib
import json
from pathlib import Path
import resource
import sys
import time
from unittest.mock import patch

import minarc as m
from optimization import splice

def cpu():
    return time.process_time()+sum(
        getattr(resource.getrusage(resource.RUSAGE_CHILDREN),k)
        for k in ('ru_utime','ru_stime'))


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def main(src, cache, folder, encode_only=False):
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    start = time.perf_counter()
    folder.mkdir(exist_ok=False)
    raw = src.read_bytes()
    receipt = json.loads((cache/'result.json').read_text())
    wire = (cache/'wire').read_bytes()
    assert sha(wire)==receipt['archive'] and sha(raw)==receipt['sha256']
    assert m.HEADER.unpack_from(wire)==(b'MNA1',len(raw),8*m.MIB,hashlib.sha256(raw).digest())
    offers = {k:(cache/k).read_bytes() for k in ('packet','online','expert','joint')}
    offers.update(images=wire[88:],literal=b'\0'+raw)
    assert m.FRAME.unpack_from(wire,48)==(len(raw),len(wire)-88,hashlib.sha256(wire[88:]).digest())
    costs = [json.loads((cache/(k+'.json')).read_text()) for k in ('packet','online','joint')]
    for row in costs:
        assert all(len(offers[k])==v for k,v in row['sizes'].items())
    sizes = {k:len(v) for k,v in offers.items()}
    prior = min(offers.values(),key=len)
    def cached(data,temp):
        assert data==raw
        return prior
    stats = {}
    out = folder/'selected'
    with patch.object(m,'member',side_effect=cached):
        m.pack(src,out,folder,8*m.MIB,(),stats=stats,automatic=True)
    selected = out.read_bytes()
    audit = stats['auto']
    detail, = audit['controller']
    assert len(selected)==audit['selected_bytes'] and audit['prior_bytes']==88+min(sizes.values())
    assert detail['cut']=='shallow_floor' and detail['lower']>=len(selected)-88
    assert selected==wire
    splice_min = splice.plan(raw)[0]
    assert splice_min>=len(prior)
    cached_cpu = sum(c['cpu'] for c in costs)+receipt['encode']['cpu']
    report = dict(source=src.name, raw_sha256=sha(raw), input_bytes=len(raw),
        archive_sha256=sha(selected),bytes=len(selected),offers=sizes,header=48,frame=40,
        member_sha256={k:sha(v) for k,v in offers.items()},
        splice_min=splice_min,auto=audit,prior_cpu=cached_cpu,
        native_stages=costs+[receipt['encode']], cpu_replay=cpu(),
        wall_replay=time.perf_counter()-start,peak_replay_kib=resource.getrusage(0).ru_maxrss)
    (folder/'encode.json').write_text(json.dumps(report,indent=2))
    if encode_only:
        return
    before, wall = cpu(), time.perf_counter()
    m.recover(out,folder/'recovered',folder,())
    report.update(decode_cpu=cpu()-before,decode_wall=time.perf_counter()-wall,
                  peak_child_kib=resource.getrusage(-1).ru_maxrss)
    before = cpu()
    restored = (folder/'recovered').read_bytes()
    assert restored==raw
    report.update(compare_cpu=cpu()-before,exact=True,restored_sha256=sha(restored),
                  elapsed=time.perf_counter()-start, cpu_total=cpu()+cached_cpu)
    (folder/'result.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    for name in ('src','cache','folder'):
        parser.add_argument(name,type=lambda x: Path(x).resolve())
    parser.add_argument('--encode-only',action='store_true')
    main(**vars(parser.parse_args()))
