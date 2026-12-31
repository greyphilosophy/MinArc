"""Context-dependent mask schedules for the pinned Calgary x86-64 reader."""
from hashlib import sha256
from pathlib import Path
from struct import pack_into, unpack_from
import sys,json,time,resource,subprocess

BASE='e9428e167754d4bf410501e739cb187721fa7e63b4ab526a5ff82f4e3a0e6faf'
TARGET='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
def require(ok):
    if not ok:
        raise ValueError('context certificate mismatch')

WINNER='05837fb605d4fa305a7e347b47bdee2dc2b1ee9f8f493c58fb44bdca0ddba156'

def partition(symbols):
    """Each dropped bit has a collision among the observed nonempty digits."""
    return [next(a for a in symbols if a^(1<<k) in symbols) for k in range(8)]


def direct(x,signed):
    return (x<64 or x>=192) if signed else x<128


def schedule(rows,signed):
    # Rank classes are determined by the actual multiset of inverse images.
    # Each reserved pair pays one extra byte per conflicting occurrence.
    from collections import Counter
    uses=Counter(x%128 for a in rows for x in a if direct(x,signed))
    count=sum(map(len,rows))
    missing=count-sum(uses.values())
    free=128-len(uses)
    require(free>0)
    # Unrank the first unused pair at or after the conventional 0x40 escape.
    # Prefer it on ties to match the pinned assembly test vector.
    def select(r):
        for k in sorted((k-32)%128 for k in uses):
            if k<=r:
                r+=1
        return (r+32)%128
    hole=select(0)
    require(hole not in uses)
    # At each eligible digit the two equivalent alternatives are a one-byte
    # literal or a two-byte escape. Both advance to the same next mask state.
    return dict(signed=signed,rank=hole,classes=len(uses),free=free,
                obligatory=missing,minimum=count+missing,
                shortest=free,alternatives=sum(1<<(count-missing-f) for f in
                                               (uses[i] for i in range(128))))


def solve(b):
    require(sha256(b).hexdigest()==BASE)
    return repack(b)

def repack(b):
    """Apply to sibling builds. Callers must verify the full inner handoff."""
    require(len(b)>1098 and b[1097]==66)
    masks=b[994:1098].split(b'B')[:-1]
    require(len(masks)==32)
    # A zero mask needs one explicit last byte. Every other mask is big endian.
    rows=[a or bytes(1) for a in masks]
    symbols=sorted(set(b''.join(rows)))
    # Conflict witnesses rule out simply stealing any one bit.
    conflicts=partition(symbols)
    menus=[schedule(rows,flag) for flag in (True,False)]
    plan=min(menus,key=lambda r:r['minimum'])
    signed=plan['signed']
    hole=2*plan['rank']
    # Shift memory before loading the signed token. On escape, CMP sets CF=0
    # for 65 or STC sets CF=1 for 64. LODSB and MOV preserve CF.
    code=bytes.fromhex('48 c1 27 08 ac 3c 41 74 05 3c 40 75 04 f9 ac eb 02 d0 f8 88 07 73 e9 83 c7 08 e2 e4')
    code=bytearray(code)
    code[6],code[10]=hole+1,hole
    code[18]=0xf8 if signed else 0xe8
    # signed seven-bit inverse. Two reserved ranks name the escape continuations.
    def token(a,end):
        q=(a*2+end)&255
        if direct(a,signed) and q not in (hole,hole+1):
            return bytes([q])
        return bytes([hole+1-end,a])
    digits=b''.join(token(x,int(i==len(a)-1)) for a in rows for i,x in enumerate(a))
    out=[]
    w=0
    it=iter(digits)
    for q in it:
        if q in (hole,hole+1):
            x,end=next(it),hole+1-q
        else:
            x,end=((q-256 if signed and q>=128 else q)//2)&255,q&1
        w=256*w+x
        if end:
            out.append(w)
            w=0
    require(out==[int.from_bytes(a,'big') for a in masks])
    d=bytearray(b)
    require(len(digits)+20<=127)  # both cursor adjustments fit signed bytes
    delta=len(code)-18
    shift=delta+len(digits)-104
    d[994:1098]=digits
    d[0xf6:0x108]=code
    for off,step in [(0xea,delta),(0x329,shift),(0x389,shift)]:
        p=off if off<0xf6 else off+delta
        pack_into('<I',d,p,unpack_from('<I',b,off)[0]+step)
    for off in (0x10b,0x126):
        d[off+delta]+=len(digits)-104
    for off in (96,104):
        pack_into('<Q',d,off,unpack_from('<Q',b,off)[0]+shift)
    require(d[1098+shift:]==b[1098:])
    require(len(digits)==plan['minimum'] and len(d)<len(b))
    return bytes(d),dict(menus=menus,conflicts=conflicts,symbols=symbols,digits=len(digits),code=len(code),size=len(d))

def benchmark(reference,corpus,work):
    start=time.process_time()
    raw=Path(corpus).read_bytes()
    require(sha256(raw).hexdigest()==TARGET)
    w,r=solve(Path(reference).read_bytes())
    require(sha256(w).hexdigest()==WINNER)
    work=Path(work).resolve()
    work.mkdir()
    path=work/'winner'
    path.write_bytes(w)
    path.chmod(0o700)
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    wall=time.monotonic()
    decoded=subprocess.check_output(['./winner'],cwd=work,env={},stdin=subprocess.DEVNULL)
    require(decoded==raw)
    t=resource.getrusage(resource.RUSAGE_CHILDREN)
    r.update(cpu=t.ru_utime+t.ru_stime-before.ru_utime-before.ru_stime,
             wall=time.monotonic()-wall,peak=t.ru_maxrss,sha=sha256(w).hexdigest(),
             raw=sha256(decoded).hexdigest(),parent=time.process_time()-start)
    (work/'result.json').write_text(json.dumps(r,indent=2))
    print(json.dumps(r))


if __name__=='__main__':
    benchmark(*(Path(p) for p in sys.argv[1:]))
