"""Finite Calgary loader transforms. Only the pinned layouts are supported."""
from hashlib import sha256
from struct import pack_into,unpack_from
from pathlib import Path
import json,os,subprocess,tempfile,time,sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from optimization.semantic import Classes,Cost

def require(ok):
    if not ok: raise ValueError('invalid transform evidence')

def digest(b):
    return sha256(b).hexdigest()

def minima(entries):
    """Map each exact key to its first minimum-cost input index."""
    frontier=Classes()
    for i,(key,cost) in enumerate(entries):
        # Only stored bytes participate in this objective. Zero other
        # coordinates express indifference, not runtime measurements.
        frontier.offer(key,Cost(cost,0,0,0),i)
    return {k:frontier.representatives(k)[0][1] for k in frontier.groups}

def safe(start,end):
    return 0<=start<=end<2**32 and start>>16==end>>16

def rewrite(blob,mask,trim,bias=0):
    # The compact mask loop from context_rank inserts ten bytes after 0xf6.
    require(bias in (0,10))
    require(0<=mask<8 and trim in (0,4))
    d=bytearray(blob)
    def u(i):
        return unpack_from('<I',blob,i)[0]
    def change(i,n):
        pack_into('<I',d,i,u(i)+n)
    def q(i):
        return unpack_from('<Q',blob,i)[0]
    require(q(96)==len(blob) and q(104)-len(blob) in (0,4))
    require(not trim or (q(104)==len(blob) and blob.endswith(bytes(trim))))
    sites=tuple(i+bias for i in (0x143,0x31a,0x355))
    boundary,end,limit=[u(i+2) for i in sites]
    start=boundary- (u(bias+(0x36c if blob[bias+0x36b]==0xba else 0x36d))-4800)
    require(start==u(bias+0x349)+5 and limit==boundary-4 and end==boundary+4800)
    require(safe(start,end))
    # All three comparisons are consumed by unsigned JB. The filter
    # advances at most 5 from limit-1, so even its overshoot is covered.
    a,b,c=(mask>>i&1 for i in range(3))
    shift=a+b+c
    change(0xea,-shift)                 # masks
    change(bias+0x322,a+b)                   # byte loop back edge
    change(bias+0x329,-shift)                # packet end
    d[bias+0x32e]-=c                         # .fail
    d[bias+0x35c]+=c                         # filter back edge
    name=bias+(0x388 if blob[bias+0x388]==0x68 else 0x389)
    require(blob[name]==0x68)
    change(name+1,-shift)
    for i,pos in reversed(list(enumerate(sites))):
        require(blob[pos:pos+2]==b'\x81\xff')
        if mask>>i&1:
            d[pos:pos+6]=b'\x66\x81\xff'+blob[pos+2:pos+4]
    if trim:del d[-trim:]
    pack_into('<QQ',d,96,len(d),q(104)-shift)
    return bytes(d)

def handoff(blob):
    # Run only locally generated variants of the pinned MinArc images.
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'loader'
        path.write_bytes(blob)
        path.chmod(0o700)
        with subprocess.Popen([path],cwd=td,env={},stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE) as child:
            exe=Path('/proc')/str(child.pid)/'exe'
            deadline=time.monotonic()+120
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    if 'memfd:' in os.readlink(exe):
                        argv=exe.with_name('cmdline').read_bytes()
                        if argv:
                            require(argv==b'm\0')
                            return exe.read_bytes()
                    time.sleep(.002)
                raise ValueError('failed handoff')
            finally:
                if child.poll() is None:child.kill()
                child.wait()
                require(not child.stdout.read())

def load_inputs():
    rows=json.loads((HERE/'inputs.json').read_text())
    require([x['id'] for x in rows]==list(range(16)))
    return rows

def stream_key(inner,base):
    # Exact framed bytes. Keep the boundaries so identical concatenations
    # with different interpretations cannot silently share an identity.
    m,s=base['main'],base['side']
    tail=inner[-(37781+m+s+18275):]
    require(len(tail)==37781+m+s+18275)
    return (m,s,tail)

def candidates(raw,base):
    require(len(raw)==base['size'] and digest(raw)==base['sha'])
    for trim in ((0,4) if base['id']!=15 else (0,)):
        for mask in range(8):
            yield mask,trim,rewrite(raw,mask,trim)

def optimize(folder,output,ids=None):
    import resource
    start=time.monotonic()
    rows=[]
    keys={}
    entries=[]
    best=None
    bases=load_inputs()
    require(ids is None or (ids and ids<=set(range(len(bases)))))
    for base in bases:
        i=base['id']
        if ids is not None and i not in ids:continue
        raw=(folder/f'{i}.run').read_bytes()
        require(digest(raw)==base['sha'])
        checkpoint=folder/f'{i}.inner'
        inner=checkpoint.read_bytes() if checkpoint.exists() else handoff(raw)
        require(digest(inner)==base['inner'])
        k=stream_key(inner,base)
        group=keys.setdefault(k,i)
        for mask,trim,image in candidates(raw,base):
            require(handoff(image)==inner)
            rows.append([i,group,mask,trim,len(image),digest(image)])
            entries.append((group,len(image)))
            if best is None or len(image)<len(best):best=image
        print(i,group,len(rows),flush=True)
    selected=minima(entries)
    winner=min(selected.values(),key=lambda j:entries[j][1])
    require(digest(best)==rows[winner][-1])
    output.write_bytes(best)
    u=resource.getrusage(-1)
    return dict(rows=rows,selected=sorted(selected.values()),winner=winner,
                wall=time.monotonic()-start,parent_cpu=time.process_time(),
                child_user=u.ru_utime,child_system=u.ru_stime,
                peak_child_kib=u.ru_maxrss,peak_parent_kib=resource.getrusage(0).ru_maxrss)

if __name__=='__main__':
    folder,out,report=map(Path,sys.argv[1:4])
    report.write_text(json.dumps(optimize(folder,out,set(map(int,sys.argv[4:])) or None),
                                 separators=(',',':'))+'\n')
