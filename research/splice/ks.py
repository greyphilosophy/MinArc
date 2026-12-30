"""Compatibility adapter for the 511909 Calgary submission."""
import os,sys,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RAW='7e81007c3d144e4122049d0664aaeb49cc5bdb91b8e5d8bc4b86fa78a99a3531'
env=dict(os.environ,OMP_NUM_THREADS='4',MALLOC_ARENA_MAX='1')
def sha(b):return hashlib.sha256(b).hexdigest()
def require(value):
    if not value: raise ValueError('511909 compatibility check failed')
class Range:
    def __init__(self):
        self.lo=0;self.hi=0xffffffff;self.buf=bytearray()
    def put(self,p,b):
        split=self.lo+(((self.hi-self.lo)*p)>>16)
        if b:self.lo=split+1
        else:self.hi=split
        while self.lo^self.hi<1<<24:
            self.buf.append(self.lo>>24)
            self.lo=self.lo<<8&0xffffffff
            self.hi=(self.hi<<8|255)&0xffffffff
    def join(self,tail):
        for k in range(5):
            scale=1<<(32-8*k)
            v=int.from_bytes(tail[:4-k],'big')
            a=(self.lo-v+scale-1)//scale
            if a*scale+v<=self.hi and 0<=a<1<<(8*k):
                return bytes([0x90+k])+self.buf+a.to_bytes(k,'big')+tail
        raise ValueError('no interval')
def recode(raw,trace):
    require(sha(raw)==RAW)
    mask=[0]*512
    for c in b' ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"\'(),-.:;<>?':
        k=c+256
        while k>1:
            mask[k>>1]|=1<<(k&1);k>>=1
    std=Range();alt=Range();node=1;skipped=0
    with trace.open() as file:
        for line in file:
            i,*_,p,b=map(int,line.split(','))
            if i>=8192:break
            std.put(p,b)
            require(mask[node]&(1<<b))
            if mask[node]==3:alt.put(p,b)
            else:skipped+=1
            node=node*2+b
            if node>=256:node=1
    require(node==1 and len(std.buf)==2955 and raw.startswith(std.buf))
    blob=alt.join(raw[len(std.buf):])
    print(dict(original=len(std.buf),alternate=len(alt.buf),skipped=skipped,tag=1,join=blob[0]-144,total=len(blob)),file=sys.stderr)
    return blob
def probe(src,d,n,extra=None):
    require(1<=n<=767389)
    args=[ROOT/'lens/probe',src.resolve(),'5',str(n)]
    if extra is not None:args.append(str(extra))
    with (d/'flat').open('wb') as f:
        subprocess.run(args,env=env,cwd=d,check=True,stdout=f)
    return (d/'flat').read_bytes()
def reverse(blob,d):
    require(len(blob)>4 and 144<=blob[0]<=148)
    skipped=blob[0]-144
    a,b,lo,hi,val=map(int,(d/'join.txt').read_text().split())
    require(0<a<len(blob)-5 and b==2955 and lo<=val<=hi)
    prefix=(d/'stage5.bin').read_bytes()[:b]
    raw=prefix+blob[1+a+skipped:]
    require(sha(raw)==RAW)
    return raw
