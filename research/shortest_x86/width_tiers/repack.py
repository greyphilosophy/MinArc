"""Rebuild both orientations and try PR 188's prefix key without recoding."""
import json
from pathlib import Path
import shutil
import sys
from ..tempering.build import link, r
from .model import generate


def run(w, source, name, render=generate):
    start = r.clock()
    w.mkdir()
    base = json.loads((source/'results.json').read_text())['rows']
    src,trie = render(name)
    for f in ('main','reader','backoff.h','composition.h','fork.h','image.ld','learned.inc'):
        shutil.copyfile(source/f,w/f)
    r.check((w/'backoff.h').read_text()==trie)
    r.check((source/'adaptive_expert.h').read_text()==src)
    main = (w/'main').read_bytes()
    image = (source/'image').read_bytes()
    at = image.index(main)
    r.check(at>=42267)
    payload = image[at-42267:at+len(main)+22826]
    packet = payload[:42267]+bytes(496323)+payload[-22826:]
    best = min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda x:x['total'])
    words = r.parse_masks(bytes.fromhex(best['digits']))
    for a,b in ((1,4),(20,21)):
        words[a], words[b] = words[b], words[a]
    rows = []
    for columns, original in zip((True,False),base,strict=True):
        elf,row = link(w,packet,columns,src)
        r.check(all(original[k]==v for k,v in row.items()))
        inner = r.handoff(elf)
        blob,packed,n = r.outer(w,inner,payload[4800:],words,speed_pm=107)
        alt = r.compact(blob,words,n)
        r.check(r.handoff(alt)==inner and len(alt)==len(main)+61369+packed)
        for key,data,p in ((0,elf,row['packed']),(87,alt,packed)):
            if not rows or len(data)<min(x['total'] for x in rows):
                (w/'winner.run').write_bytes(data)
            rows.append(dict(columns=columns,key=key,packed=p,total=len(data),
                             sha=r.sha256(data).hexdigest()))
    result = dict(rows=rows,cost=r.elapsed(start),
                  sources=[r.sha256(s.encode()).hexdigest() for s in (src,trie)])
    (w/'repack.json').write_text(json.dumps(result,indent=2)+'\n')
    print(name,[x['total'] for x in rows],flush=True)
    return result


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
