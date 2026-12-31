from pathlib import Path
import resource,hashlib,time,subprocess,tempfile,sys,json,os
def sha(x):return hashlib.sha256(x).hexdigest()
def usage(who=0):
    r=resource.getrusage(who)
    return (r.ru_utime,r.ru_stime)
def split(before,after):
    u,s=(round(b-a,6) for a,b in zip(before,after))
    return dict(user=u,system=s,cpu=round(u+s,6))
def check(b):
    if not b:raise ValueError("verification failed")
start=time.monotonic()
exe=Path(sys.argv[1]).read_bytes()
check(len(exe)==572801 and sha(exe)=='68fcdbfbb2383e93c0b53037543c5cc92a288c0df163b0606d5a2ec036da6244')
corpus=Path(sys.argv[2])
files=[]
for line in Path(__file__).resolve().parents[2].joinpath('calgary.sha256').read_text().splitlines():
    h,name=line.split()
    data=(corpus/name).read_bytes()
    check(sha(data)==h)
    files.append((name,data,h))
target=b''.join(x for n,x,h in files)
check(len(set(n for n,x,h in files))==14==len(files) and len(target)==3141622 and sha(target)=='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
print('Verified inputs',sha(exe),sha(target),flush=True)
with tempfile.TemporaryDirectory() as td:
    a=Path(td)/'candidate'
    a.write_bytes(exe);a.chmod(0o700)
    check(a.read_bytes()==exe)
    prep=usage(); t=time.monotonic()
    with subprocess.Popen(['./candidate'],env={},cwd=td,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True) as p:
        while True:
            try:
                out,err=p.communicate(timeout=300);break
            except subprocess.TimeoutExpired:
                try:
                    vals=Path('/proc/%d/stat'%p.pid).read_text().split(') ')[-1].split()
                    print('elapsed',round(time.monotonic()-t),'CPU',sum(map(int,vals[11:13]))/os.sysconf('SC_CLK_TCK'),flush=True)
                except OSError:pass
        wall=time.monotonic()-t
        capture=usage()
        check(p.returncode==0 and err==b'' and list(Path(td).iterdir())==[a])
    Path('calgary.raw').write_bytes(out)
    check(out==target and len(out)==3141622)
    offset=0;rows=[]
    for name,data,h in files:
        part=out[offset:offset+len(data)]
        check(part==data and sha(part)==h)
        rows.append(dict(file=name,offset=offset,size=len(part),sha256=h,equal=True))
        offset+=len(part)
    check(offset==len(out))
r=dict(status='PASS',elf=sha(exe),size=len(exe),output=sha(out),bytes=len(out),files=rows,exit=p.returncode,stderr_bytes=len(err),cpu_model=next(l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),peak_decoder_rss_KiB=resource.getrusage(-1).ru_maxrss,decoder_elapsed=wall,decoder=split((0,0),usage(-1)),setup=split((0,0),prep),capture=split(prep,capture),comparison=split(capture,usage()),wall=time.monotonic()-start)
Path('receipt.json').write_text(json.dumps(r,indent=2))
print('PASS',r['decoder'],r['wall'])
