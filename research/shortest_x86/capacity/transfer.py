"""Raw book1 contraction portfolio."""
from . import dual
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json

MODELS = [(4,256,2,0),(32,27,7,12)]
RULES = ['fixed','truncate','project','merge','distill','progressive','basis']


def run(data,i):
    k,w,r,m=MODELS[i//len(RULES)]
    rule=i%len(RULES)
    return dual.build_plan(data,RULES[rule],(1,k,w),verify=True,
                           rate64=r,differ=m,transfer=rule)


def search(data,jobs=1):
    if not 32768 < len(data) <= 1 << 26:
        raise ValueError('input must extend past the contraction point')
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(lambda i:run(data,i),range(len(MODELS)*len(RULES))))
    winner=min(entries,key=lambda x:len(x[0]))
    return winner[0],dict(input_sha256=dual.sfx.sha(data),size=len(data),
                          cut=(len(data)//2//16384+1)*16384,
                          rows=[r for _,r in entries],total=len(winner[0]))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    blob,report=search(args.source.read_bytes(),args.jobs)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
