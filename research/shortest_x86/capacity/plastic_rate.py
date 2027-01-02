"""Causal per-slot learning, stopping and restarting on the masked 72/64 reader."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from . import discovery as d
from . import dual


def grid(fractional=False):
    if fractional:
        return grid()+[[3,256,k,47] for k in (1,2,3)]+[[3,2048,2,47]]
    return [[0,0,0,47]]+[[mode,period,floor,47] for mode in (1,2)
                         for period in (256,2048) for floor in (0,1)]


def build(data,p):
    if p not in grid(True):
        raise ValueError('out of grid')
    blob,r=dual.build_plan(data,str(p),(1,64,30),verify=True,rate64=1,differ=12,
                           guide=(8,1),phase=(64,3.75,32768),banks=2,plastic=tuple(p[:3]))
    return blob,dict(r,plan=p,sizes=[r['builds'][k] for k in d.OPTIONS])


def proof(rows,fractional=False):
    if [r['plan'] for r in rows]!=grid(fractional):
        raise ValueError('incomplete or reordered policies')
    for r in rows:
        mode,period,floor,mask=r['plan']
        if (r['sizes']!=[r['builds'][k] for k in d.OPTIONS] or
                min(r['sizes'])!=r['total'] or r['total']!=r['reader']+r['stream'] or
                r['decode'] is None or r['switch']!=rows[0]['switch']):
            raise ValueError('inconsistent measurement')
        if mode==3:
            activity=r['fractional_activity']
            if len(activity)!=72 or any(activity[mask]):
                raise ValueError('invalid fractional slots')
            decisions=0
            for reduced,returns,doubled,completed in activity:
                if (min(reduced,returns,doubled,completed)<0 or returns>reduced
                        or not 0<=reduced-completed<=1 or returns>completed):
                    raise ValueError('invalid fractional counts')
                decisions+=reduced+doubled
            if decisions>r['comparison']['blocks']:
                raise ValueError('excess decisions')
        elif mode:
            if len(r['activity'])!=72 or any(r['activity'][mask]):
                raise ValueError('invalid physical slots')
            for stops,restarts,boosts,paused in r['activity']:
                if (not 0<=stops-restarts<=1 or min(stops,restarts,boosts,paused)<0
                        or (floor and (stops or paused))):
                    raise ValueError('invalid transition counts')
    i=min(range(len(rows)),key=lambda j:rows[j]['total'])
    source=Path(__file__).with_name('PlasticRate.lean').read_text().removeprefix('import Std')
    expected='MinArc.PlasticRate.grid'
    if fractional:
        expected+=' ++ MinArc.PlasticRate.Fractional.plans'
    return source+d.certificate(rows,i,adaptive=True)+f"""
theorem plasticCoverage : Measured.plans = {expected} := by decide
"""


def finish(data,rows,fractional=False):
    d.lean(proof(rows,fractional))
    idx=min(range(len(rows)),key=lambda j:rows[j]['total'])
    return dict(input_sha256=dual.sfx.sha(data),length=len(data),rows=rows,selected=idx)


def search(data,jobs=1,fractional=False):
    if not 4<=len(data)<=1<<26:
        raise ValueError('invalid input length')
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(lambda p:build(data,p),grid(fractional)))
    report=finish(data,[r for _,r in entries],fractional)
    return entries[report['selected']][0],report


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--fractional',action='store_true')
    args=parser.parse_args()
    blob,report=search(args.source.read_bytes(),args.jobs,args.fractional)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
