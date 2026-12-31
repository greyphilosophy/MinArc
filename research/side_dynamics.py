"""Exact counter retention experiment on the fixed line-break trajectory."""
import hashlib,json,struct,sys,time
from pathlib import Path

def events(raw,tape):
    starts=[111261,880032,2238715,2291876,1593288]
    assert hashlib.sha256(tape).hexdigest()=='b08b0d967cb7df31f71ab0140ab5755e7aecd02bda3d1c8ed01ec3a9e7db9e1b'
    for file,length,p,c,d,y in struct.iter_unpack('<6I',tape):
        if length==0xffffffff:
            assert y==1
            continue
        assert raw[d]==(10 if y else 32) and raw[d+1]==c
        col=min(d-starts[file],d-1-raw.rfind(b'\n',max(starts[file],d-200),d))
        word=0
        while d+1+word<len(raw) and raw[d+1+word]>32:
            word+=1
        key=2*((p-97)//3)+(c<97) if file<2 else 0
        idx=min(100,col+word*(3 if not file else 2 if file==1 else 4)//4)//(2 if not file else 5 if file==1 else 3)*32+key
        yield file,idx,y

def intervals(rows,cap):
    prev=-1
    for f,i,y in rows:
        if f!=prev:
            prev=f
            counts=[[1,1] for _ in range(2048)]
        a,b=counts[i]
        yield a,b,y
        counts[i][y]+=2 if f==1 else 5
        if cap and sum(counts[i])>=cap:
            counts[i]=[(x+1)//2 for x in counts[i]]

def run(rows,cap):
    lo,r=0,0xffffffff
    buf=bytearray([0])
    for a,b,y in intervals(rows,cap):
        r//=a+b
        lo+=a*r*y
        r*=b if y else a
        assert r>0
        if lo>>32:
            j=len(buf)-1
            while buf[j]==255:
                buf[j]=0
                j-=1
            buf[j]+=1
            lo&=0xffffffff
        while r<1<<24:
            buf.append(lo>>24)
            lo=(lo<<8)&0xffffffff
            r<<=8
    buf.extend(lo.to_bytes(4,'big'))
    code=int.from_bytes(buf[:5],'big')
    pos,r=5,0xffffffff
    for a,b,y in intervals(rows,cap):
        r//=a+b
        bit=int(code>=a*r)
        assert bit==y
        code-=bit*a*r
        r*=b if bit else a
        while r<1<<24:
            code=256*code+buf[pos]
            pos+=1
            r*=256
    assert pos==len(buf)
    return buf

if __name__=='__main__':
    start=time.process_time()
    raw,tape,wrap=[Path(p).read_bytes() for p in sys.argv[1:]]
    rows=list(events(raw,tape))
    assert run(rows,0)==wrap
    prices={cap:len(run(rows,cap)) for cap in [64,128,256,512,1024,2048,4096,8192]}
    print(json.dumps(dict(events=len(rows),prior=len(wrap),prices=prices,cpu=time.process_time()-start)))
