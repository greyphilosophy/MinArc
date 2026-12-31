"""Independent data-only check. No execution of an input binary."""
from pathlib import Path
import json
from search import require,partition,schedule

def audit():
    d=json.loads((Path(__file__).parent/'prices.json').read_text())
    masks=bytes.fromhex(d['original']).split(b'B')
    require(len(masks)==33 and not masks.pop())
    words=[a or bytes(1) for a in masks]
    counts=[x for a in words for x in a]
    require(len(counts)==76 and len(d['original'])==208)
    line=next(l for l in (Path(__file__).parent/"ContextRank.lean").read_text().splitlines() if l.startswith("def observed :"))
    require(json.loads(line.split(":=")[1])==counts)
    require(partition(sorted(set(counts)))==d['conflicts'])
    for k,entry in enumerate(d['menus']):
        signed=k==0
        require(schedule(words,signed)==entry)
        # Independent inverse computed from the decoder's input alphabet.
        ranks=[(r-128 if signed and r>=64 else r)%256 for r in range(128)]
        prices=[sum(1 if x in ranks and x!=bad else 2 for x in counts)
                for bad in ranks]
        require(min(prices)==entry['minimum'])
        require(prices.count(min(prices))==entry['shortest'])
        require(sum(2**(152-p) for p in prices)==entry['alternatives'])
    require([r['minimum'] for r in d['menus']]==[85,130])
    require(d['size']==571350-104-18+28+85==571341)
    print('Verified fixed-mask lower bound and multiplicities')

if __name__=='__main__':
    audit()
