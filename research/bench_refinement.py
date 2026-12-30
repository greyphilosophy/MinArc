"""Replay both image searches over the same fresh ordinary packets."""
import json
import os
from pathlib import Path
import resource
import sys
import tempfile
import time
from unittest.mock import patch

from research.ordinary_images import jobs
from research.decode_refinement import usage, decode


def bench(lab, src, variant, early=None):
    target = lab/variant/src.name
    target.mkdir(exist_ok=False)
    software = lab/'control' if variant=='base' else Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(software))
    import minarc as m
    assert m.ROOT == software and (m.CORE/'joint_read').is_file()
    costs = []
    seen = []
    offer = lab/'ordinary'/src.name
    # For long streams the image stage and decoding can start before the
    # ordinary stage finishes. The collector requires exact equality with
    # the freshly regenerated packet, and charges ALL three ordinary jobs.
    raw = src.read_bytes()
    if early:
        ref = json.loads((software/'evidence/decoded-gradient.json').read_text())['corpora'][src.name]
        assert ref['selected_sha256']==m.digest(early)
        assert ref['challenger']['raw_sha256']==m.digest(src)
        prior = early.read_bytes()[88:]
    else:
        assert all((offer/(op+'.json')).is_file() for op in jobs(src))
    orig_run = m.run

    def replay(exe, args, cwd, dest=None, stdin=None):
        if exe=='pack.py':
            seen.append('packet')
            os.link(offer/'packet',args[1])
        elif exe=='online' and args[0]=='pair':
            seen.append('online')
            os.link(offer/'online',dest)
            os.link(offer/'expert',args[2])
        elif exe=='joint' and args[0]=='c':
            seen.append('joint')
            os.link(offer/'joint',dest)
        else:
            assert exe=='joint' and args[0]=='i'
            return orig_run(exe,args,cwd,dest,stdin)
        return 0

    def scheduled(data,temp):
        assert raw==data
        path=temp/'raw'
        path.write_bytes(raw)
        return m.image_upgrade(data,path,prior,temp,{})

    os.environ['MINARC_VERBOSE']='1'
    wire=target/'wire'
    start,wall=usage(),time.monotonic()
    with tempfile.TemporaryDirectory(dir=target) as td:
        if early:
            with patch.object(m,'member',scheduled):
                m.pack(src,wire,Path(td),8*m.MIB,())
        else:
            with patch.object(m,'run',replay):
                m.pack(src,wire,Path(td),8*m.MIB,(),ledger=costs)
            assert seen==jobs(src)
    enc=dict(cpu=round(usage()-start,6),wall=round(time.monotonic()-wall,6),
             peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    (target/'encode.json').write_text(json.dumps(enc))
    sys.stderr.flush()
    out=target/'out'
    # The only changed routes depend on a BMP or JPEG signature. For
    # unchanged historical streams the updated reader can decode a copy
    # of this run's control while the new encoder builds. Require exact
    # equality of the two independent encodes before using its output.
    pre=lab/'overlap'/src.name
    overlap=variant=='trial' and early and (pre/'wire').exists()
    if overlap:
        assert wire.read_bytes()==(pre/'wire').read_bytes()
        deadline=time.monotonic()+1800
        while not (pre/'done').is_file():
            if time.monotonic()>deadline:
                raise RuntimeError('overlap decoder did not finish')
            time.sleep(3)
        dec=json.loads((pre/'done').read_text())
        os.link(pre/'out',out)
    else:
        dec=decode(software,wire,out)
    start=usage()
    assert out.read_bytes()==raw and m.digest(out)==m.digest(src)==dec['sha256']
    compare=round(usage()-start,6)
    result=dict(archive=m.digest(wire),bytes=wire.stat().st_size,sha256=m.digest(src),
                n=len(raw),scheduled=bool(early),overlap=bool(overlap),encode=enc,decode=dec,compare_cpu=compare,
                exact=True,offers=costs[0] if costs else {})
    (target/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(variant,src.name,result['bytes'],enc['cpu'],dec['cpu'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    bench(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],
          Path(sys.argv[4]).resolve() if len(sys.argv)>4 else None)
