"""Usage: python3 alphabet_benchmark.py /path/to/MinArc /path/to/calgary newfolder [--bank] [--alphabets]"""
import json,sys,subprocess as sp, tempfile
from pathlib import Path as P
repo,src,dest=map(P,sys.argv[1:4])
sys.path.insert(0,str(repo.resolve()))
from calgary_outcomes import table, unpack, sha, CORPUS
from minarc import HEADER,FRAME
def check(b):
    if not b:raise ValueError("benchmark mismatch")
entries=sorted((p.name.lower(),p.read_bytes()) for p in src.iterdir() if p.is_file())
hashes={s.split()[1]:s.split()[0] for s in (repo/'research/calgary.sha256').read_text().splitlines() if s}
check(len(entries)==14 and {k:sha(v).hex() for k,v in entries}==hashes)
data=b''.join(v for _,v in entries)
check(sha(data).hex()==CORPUS)
folder=table(entries)
dest.mkdir()
flags=sys.argv[4:]
with tempfile.TemporaryDirectory() as t:
    s=P(t)/'input';s.write_bytes(data)
    a=P(t)/'archive'
    print('Encoding',len(data),flags,flush=True)
    info=json.loads(sp.check_output([sys.executable,repo/'minarc.py','compress',s,a,*flags]))
    blob=folder+a.read_bytes()
    arc=dest/'Calgary.mfd'
    arc.write_bytes(blob)
    (dest/'encode.json').write_text(json.dumps(info,indent=2))
    start=len(folder)+HEADER.size+FRAME.size
    print('Decoding',len(blob),blob[start:start+4],flush=True)
    files=unpack(arc.read_bytes())
    check(files==entries)
    report=dict(flags=flags,source_bytes=len(data),source_sha256=CORPUS,archive_bytes=len(blob),archive_sha256=sha(blob).hex(),directory=len(folder),header=HEADER.size,frame=FRAME.size,member_bytes=len(blob)-start,member_tag=blob[start:start+4].hex(),verified={k:sha(v).hex() for k,v in files})
    (dest/'verified.json').write_text(json.dumps(report,indent=2))
    print('Verified',len(files),sha(blob).hex(),flush=True)
