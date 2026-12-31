"""Reprice equivalent FIFO implementations using a previous full recode."""
import json
from pathlib import Path
import shutil
import sys

from ..tempering.build import link, r
from .models import generate


def run(w,source,name):
    r.check(name in ('wrap5120','reset5120'))
    reprice(w,source,name,'fifo5120',generate)


def reprice(w,source,name,base_name,render):
    start = r.clock()
    w.mkdir()
    original = json.loads((source/'results.json').read_text())['rows'][0]
    r.check(original['name']==base_name)
    for f in ('main','reader','backoff.h','composition.h','fork.h','image.ld','learned.inc'):
        shutil.copyfile(source/f,w/f)
    # The outer packer overwrites payload. Recover the uncompressed packet
    # from the final inner image, before its section table.
    main = (w/'main').read_bytes()
    image = (source/'image').read_bytes()
    offset = image.index(main)
    payload = image[offset-42267:offset+len(main)+22826]
    r.check(len(main)==original['main'] and payload[42267:-22826]==main)
    # link substitutes main for this fixed-width placeholder.
    packet = payload[:42267]+bytes(496323)+payload[-22826:]
    src,trie = render(name)
    r.check(trie==(w/'backoff.h').read_text())
    rows = []
    for columns in (True,False):
        elf,row = link(w,packet,columns,src)
        print(name,columns,row['total'],flush=True)
        if not rows or row['total']<rows[0]['total']:
            (w/'winner.run').write_bytes(elf)
        rows.append(dict(row,name=name,forecast=original['forecast'],groups=original['groups']))
    rows[-1]['pair_cost']=r.elapsed(start)
    (w/'results.json').write_text(json.dumps(dict(rows=rows,cost=r.elapsed(start),
                                                 reused=base_name),indent=2)+'\n')


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
