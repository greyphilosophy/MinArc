"""Stage the optional new member separately from the full General control."""
import hashlib
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

import minarc as m


def measured(cmd, out):
    t = time.monotonic()
    a = resource.getrusage(resource.RUSAGE_CHILDREN)
    with out.open('wb') as f, out.with_suffix('.log').open('wb') as log:
        subprocess.run(cmd, stdout=f, stderr=log, check=True)
    b = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(cpu=round(b.ru_utime+b.ru_stime-a.ru_utime-a.ru_stime,5),
                wall=round(time.monotonic()-t,5), peak_kib=b.ru_maxrss)


def trial(src, folder):
    folder.mkdir()
    raw = src.read_bytes()
    assert 32768 <= len(raw) <= 8*m.MIB
    packet = folder/'packet'
    enc = measured([m.CORE/'joint','c',src],packet)
    start = time.process_time()
    blob = packet.read_bytes()
    assert blob[:4] == b'JX01' and len(blob) <= len(raw)+1
    wire = folder/'wire'
    wire.write_bytes(m.HEADER.pack(m.MAGIC,len(raw),8*m.MIB,hashlib.sha256(raw).digest()) +
                     m.FRAME.pack(len(raw),len(blob),hashlib.sha256(blob).digest())+blob)
    frame = time.process_time()-start
    decoded = folder/'decoded'
    dec = measured([sys.executable,m.ROOT/'minarc.py','decompress',wire,decoded,'-j1'],folder/'decoder')
    start = time.process_time()
    if decoded.read_bytes() != raw:
        raise ValueError('round trip failed')
    compare = time.process_time()-start
    result = dict(raw_sha256=m.digest(src),archive_sha256=m.digest(wire),
                  bytes=wire.stat().st_size,encode=enc,frame_cpu=frame,decode=dec,
                  compare_cpu=compare,exact=True,
                  ledger=(folder/'packet.log').read_text().splitlines())
    (folder/'trial.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    trial(Path(sys.argv[1]),Path(sys.argv[2]))
