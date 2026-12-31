"""Price and independently replay every General SPB1 offer for a raw image."""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import minarc as m


def digest(data):
    return hashlib.sha256(data).digest()


def frame(raw,packet):
    return (m.HEADER.pack(m.MAGIC,len(raw),8*m.MIB,digest(raw))+
            m.FRAME.pack(len(raw),len(packet),digest(packet))+packet)


def clock():
    r=[resource.getrusage(i) for i in (0,-1)]
    return [time.monotonic(),sum(a.ru_utime+a.ru_stime for a in r)]


def elapsed(start):
    return [round(a-b,6) for a,b in zip(clock(),start)]


def bench(src,directory,modes=m.SPATIAL_MODES):
    start=clock()
    raw=src.read_bytes()
    if not 4096<=len(raw)<=8*m.MIB:
        raise ValueError('one eligible member required')
    directory.mkdir()
    exe=m.CORE/'spatial'
    rows=[]
    winner=frame(raw,b'\0'+raw)
    for mode in modes:
        t=clock()
        packet=subprocess.check_output([exe,'c',src,str(mode)])
        wire=frame(raw,packet)
        archive=directory/f'{mode}.mna'
        expanded=len(packet)>len(raw)+1
        if expanded:
            archive=archive.with_suffix('.spb')
        archive.write_bytes(packet if expanded else wire)
        encode=elapsed(t)
        t=clock()
        restored=directory/f'{mode}.raw'
        if expanded:
            # General never emits a member larger than the literal.
            restored.write_bytes(subprocess.check_output([exe,'d',archive]))
        else:
            subprocess.run([sys.executable,m.ROOT/'minarc.py','decompress',archive,restored,
                        '-j','1'],check=True,stdout=subprocess.DEVNULL)
        if restored.read_bytes()!=raw:
            raise ValueError('replay mismatch')
        rows.append(dict(mode=mode,width=int.from_bytes(packet[8:12],'little'),
                         expanded=expanded,payload=len(packet)-17,total=len(wire),sha=digest(wire).hex(),
                         encode=encode,decode=elapsed(t)))
        if len(wire)<len(winner):
            winner=wire
        print(rows[-1],file=sys.stderr,flush=True)
    (directory/'winner.mna').write_bytes(winner)
    receipt=dict(raw=len(raw),sha=digest(raw).hex(),rows=rows,minimum=len(winner),
                 reader=exe.stat().st_size,peak_kib=max(resource.getrusage(i).ru_maxrss for i in (0,-1)),
                 total=elapsed(start))
    (directory/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':
    bench(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
