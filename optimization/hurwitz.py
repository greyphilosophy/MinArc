"""Installed-reader finite Hurwitz members for MinArc General."""
from pathlib import Path
import subprocess

TOOL=Path(__file__).resolve().parents[1]/'core/hurwitz_codec'
TAG=b'\x03'
MODES=(1,2,3,4,7,8,15)
LIMIT=8<<20


def invoke(op,mode,n,data):
    if mode not in MODES or not 0<n<=LIMIT:
        raise ValueError('invalid Hurwitz configuration')
    result=subprocess.run([TOOL,op,str(mode),str(n)],input=data,capture_output=True)
    if result.returncode:
        raise ValueError('invalid Hurwitz stream')
    return result.stdout


def encode(data,mode):
    return TAG+bytes([mode])+invoke('c',mode,len(data),data)


def decode(packet,n):
    if len(packet)<6 or packet[:1]!=TAG:
        raise ValueError('invalid Hurwitz member')
    return invoke('d',packet[1],n,packet[2:])


def select(old,candidates):
    for packet in candidates:
        if len(packet)<len(old):
            old=packet
    return old


def choose(data,old):
    if len(old)<=6 or len(data)>LIMIT:
        return old
    winner=select(old,(encode(data,m) for m in MODES))
    if winner is not old and decode(winner,len(data))!=data:
        raise ValueError('Hurwitz replay mismatch')
    return winner


# Automatic policy. Sampling schedules work only; no partial stream is sent.
PAGE=4096


def shortlist(sample):
    pairs=len(sample)-1
    if pairs<=0:
        return ()
    seen=set(zip(sample,sample[1:]))
    if 8*(pairs-len(seen))<pairs:
        return ()
    repeated=sum(a==b for a,b in zip(sample,sample[1:]))
    return (7,4) if 2*repeated>=pairs else (2,3)


def screen(data,old):
    """Return the exact selected packet and a per-member work receipt."""
    from time import monotonic_ns, process_time_ns
    from resource import getrusage, RUSAGE_CHILDREN

    def cpu():
        usage=getrusage(RUSAGE_CHILDREN)
        return process_time_ns()+round((usage.ru_utime+usage.ru_stime)*1e9)

    start,wall=cpu(),monotonic_ns()
    n=len(data)
    detail=dict(raw=n,prior=len(old),probes=[],trials=[])

    def finish(reason,packet=old):
        detail.update(reason=reason,selected=len(packet),cpu_ns=cpu()-start,
                      wall_ns=monotonic_ns()-wall)
        return packet,detail

    if not 16<=n<=LIMIT or len(old)<=6 or 16*len(old)<=n:
        return finish('size_or_ratio')
    sample=data[:PAGE]
    modes=shortlist(sample)
    if not modes:
        return finish('few_recurring_pairs')
    if not TOOL.is_file():
        return finish('helper_missing')
    if n>PAGE:
        for mode in modes:
            probe=encode(sample,mode)
            detail['probes'].append((mode,len(probe)))
        mode,size=min(detail['probes'],key=lambda row:row[1])
        if size*n>=len(old)*PAGE:
            return finish('weak_prefix')
        modes=(mode,)
    best=old
    for mode in modes:
        packet=encode(data,mode)
        detail['trials'].append((mode,len(packet)))
        if len(packet)<len(best):
            best=packet
    if best is old:
        return finish('incumbent')
    if decode(best,n)!=data:
        raise ValueError('automatic Hurwitz replay mismatch')
    return finish('verified_win',best)
