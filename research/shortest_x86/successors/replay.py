"""Replay last plan's arithmetic decisions against the independent originals."""
import json
import subprocess as sp
from .bench import digest, X, handoff, check, clock, elapsed
from .models import render
from ..sharing.run import decoder, image
from ..champions.universe import verify_output


def replay(w, corpus):
    start=clock()
    r=json.loads((w/'ledger.json').read_text())['rows'][-2]
    check(r['columns'] and digest(w/'forecast')==r['forecast'])
    path=w/(r['name']+'-1.run')
    check(digest(path)==r['sha'])
    inner=handoff(path.read_bytes())
    n=r['main']
    packet=inner[-(42267+n+22826):]
    reader=decoder(w,n,True).replace('cursor=42581;','cursor=42267;')
    reader=reader.replace('packet+'+str(42581+n),'packet+'+str(42267+n))
    src,trie=render(r['name'])
    (w/'adaptive_expert.h').write_text(src)
    (w/'backoff.h').write_text(trie)
    check(image(w,reader,packet)==inner)
    image(w,reader,packet,True)
    result=sp.run([w/'image'],env={},capture_output=True,stdin=sp.DEVNULL)
    files={line.split()[1]:(corpus/line.split()[1]).read_bytes()
           for line in (X.parent/'calgary.sha256').read_text().splitlines()}
    verify_output(files)
    check(not result.returncode and not result.stderr and result.stdout==b''.join(files.values()))
    out=dict(sha=r['sha'],cached=True,exact=True,cost=elapsed(start),size=len(result.stdout))
    (w/'cached.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)
