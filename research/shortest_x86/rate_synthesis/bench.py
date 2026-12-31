from pathlib import Path as P
import hashlib,resource,json,sys,time,subprocess as sp,tempfile,struct
def clock():
    return [time.monotonic(),*(sum(getattr(resource.getrusage(i),f) for i in (0,-1)) for f in ('ru_utime','ru_stime'))]
def elapsed(start):
    return dict(zip(['wall','user','system'],[round(a-b,6) for a,b in zip(clock(),start)]),maxrss_KiB=resource.getrusage(-1).ru_maxrss)
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok):
    if not ok:raise ValueError('verification failed')
def normalize(front):
    buf=bytearray(front)
    i=0
    while i+4<len(buf):
        if buf[i] in (232,233):
            t=i+5+int.from_bytes(buf[i+1:i+5],'little',signed=True)
            if 256<=t<min(65536,len(buf)):
                buf[i+1:i+5]=t.to_bytes(4,'big')
                i+=4
        i+=1
    return bytes(buf)
def run(*args,data=None):
    return sp.check_output(args,input=data,timeout=1200)
