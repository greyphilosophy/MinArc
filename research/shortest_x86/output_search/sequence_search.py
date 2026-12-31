"""Search variable word groupings in recognized resource forks."""
import argparse
import itertools
import json
from optimality import incumbent
from pathlib import Path
import resource
import tempfile

from discover import build, calgary, clock, digest, elapsed, encode
from object_search import definitions as base, region

GRID=list(itertools.product(range(2),range(4)))


def definitions(plan,start,size):
    cfg=base((2,0),start,size)
    if plan is None:
        return cfg
    boundary,features=plan
    return cfg+[f'-DBOUNDARY={boundary}',f'-DFEATURES={features}']


def main(definitions=definitions, ledger="sequence.json", description=__doc__):
    parser=argparse.ArgumentParser(description=description)
    parser.add_argument('target',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    begin=clock()
    data=calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if len(data)>=1<<24:
        parser.error('target too large')
    start,size=region(data)
    args.out.mkdir()
    mid=start+max(0,(size//2-32768)//4*4)
    sample=data[mid:min(mid+65536,start+size)]
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        prices=[len(encode(folder,sample,definitions(k,0,len(sample)))) for k in GRID]
        leaders=[min((k for k in GRID if k[0]==w),key=lambda k:prices[GRID.index(k)])
                 for w in (0,1)]
        result=dict(start=start,size=size,target=digest(data),sample=digest(sample),
                    prices=prices,screen=elapsed(begin),rows=rows)
        for plan in [None]+leaders:
            image,row=build(folder,data,data,9,False,definitions=definitions(plan,start,size))
            rows.append(dict(row,plan=plan))
            if len(image)<result.get('bytes',1<<40):
                result.update(bytes=len(image),winner=digest(image))
                (args.out/'winner.run').write_bytes(image)
            result.update(total=elapsed(begin),peak=[resource.getrusage(i).ru_maxrss for i in (0,-1)])
            result['optimality'] = incumbent(result)
            (args.out/ledger).write_text(json.dumps(result,indent=2)+'\n')
            print(plan,len(image),flush=True)


if __name__=='__main__':
    main()
