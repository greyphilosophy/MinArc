"""Replay the new General competition over a verified single-member parent."""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import minarc as m


def usage():
    return sum(x.ru_utime+x.ru_stime for x in
               (resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)))


def trial(src, old, dest):
    if not (m.CORE/"joint").is_file() or not (m.CORE/"joint_read").is_file():
        raise RuntimeError("build both General helpers before measurement")
    dest.mkdir(parents=True, exist_ok=False)
    raw, wire = src.read_bytes(), old.read_bytes()
    digest = hashlib.sha256(raw).digest()
    p = wire[88:]
    assert 0 < len(raw) <= 8*m.MIB
    assert m.HEADER.unpack(wire[:48]) == (b'MNA1',len(raw),8*m.MIB,digest)
    assert m.FRAME.unpack(wire[48:88]) == (len(raw),len(p),hashlib.sha256(p).digest())
    costs = {}
    def cached(data, temp):
        assert data == raw
        path = temp/'raw'
        path.write_bytes(data)
        return m.image_upgrade(data,path,p,temp,costs)
    os.environ['MINARC_VERBOSE']='1'
    start,wall = usage(),time.monotonic()
    new = dest/'wire'
    with tempfile.TemporaryDirectory(dir=dest) as temp, patch.object(m,'member',cached):
        m.pack(src,new,Path(temp),8*m.MIB,())
    enc,elapsed=usage()-start,time.monotonic()-wall
    assert new.stat().st_size == min(len(wire),88+costs.get('images',len(p)))
    if new.stat().st_size == len(wire):
        assert new.read_bytes()==wire
    wall=time.monotonic()
    out=dest/'out'
    receipt=json.loads(subprocess.check_output(
        [sys.executable,m.ROOT/'minarc.py','decompress',new,out,'-j1']))
    decode_wall=time.monotonic()-wall
    check=time.process_time()
    if out.read_bytes()!=raw or m.digest(out)!=digest.hex():
        raise ValueError('decoded bytes differ')
    row=dict(source=src.name,n=len(raw),sha256=digest.hex(),parent=m.digest(old),
             archive=m.digest(new),old=len(wire),new=new.stat().st_size,
             image_member=costs.get('images'),exact=True,encode_cpu=round(enc,6),
             encode_wall=round(elapsed,6),decode_cpu=receipt['cpu_s'],
             decode_wall=round(decode_wall,6),compare_cpu=round(time.process_time()-check,6),
             subprocess_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
             decode_peak_kib=receipt['peak_process_KiB'])
    (dest/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    print(json.dumps(row),flush=True)


if __name__=='__main__':
    trial(*(Path(x).resolve() for x in sys.argv[1:]))
