"""Per-expert moving average search for the x86-64 standalone optimizer."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
from . import dual, discovery as d

GRID=[[0,0,0,0]]+[[b,t,1024,4096] for b in (4,16,64) for t in (0,256,384)]


def build(data,p):
    b,t,_,_=p
    blob,row=dual.build_plan(data,str(p),(1,32,27),verify=False,rate64=1,differ=12,
                             guide=(8,1),phase=(64,3.75,32768),
                             regional=(b,t) if b else None)
    row.update(plan=p,sizes=[row['builds'][k] for k in d.OPTIONS])
    return blob,row


def proof(rows):
    if [r['plan'] for r in rows]!=GRID:
        raise ValueError('incomplete or reordered regional grid')
    for r in rows:
        if r['sizes']!=[r['builds'][k] for k in d.OPTIONS] or (
                min(r['sizes'])!=r['total'] or r['reader']+r['stream']!=r['total']):
            raise ValueError('inconsistent standalone prices')
    idx=min(range(len(rows)),key=lambda i:rows[i]['total'])
    control=rows[0]['total']
    selected=rows[idx]['total']
    ungated=min(r['total'] for r in rows if r['plan'][1]==0)
    return (Path(__file__).with_name('Plasticity.lean').read_text().removeprefix('import Std')
            +d.certificate(rows,idx,adaptive=True)+f'''
namespace Measured
theorem coverage : plans = MinArc.Plasticity.grid := by decide
theorem fallback : (rows[pick rows]?.map Row.price).getD 0 ≤
    (rows.head?.map Row.price).getD 0 := by decide
theorem saved : (rows[0]?.map Row.price).getD 0 =
    (rows[{idx}]?.map Row.price).getD 0 + {control-selected} := by decide
theorem persistenceBenefit :
    ([0,1,4,7] : List Nat).all (fun i =>
      decide ({selected} + {ungated-selected} ≤ (rows[i]?.map Row.price).getD 0)) = true := by decide
end Measured
''')


def report(data,rows):
    if any(r['decode'] is None for r in rows):
        raise ValueError('missing standalone recovery')
    d.lean(proof(rows))
    return dict(input_sha256=dual.sfx.sha(data),length=len(data),rows=rows,
                selected=min(range(len(rows)),key=lambda i:rows[i]['total']))


def search(data,jobs=1):
    if not 4<=len(data)<=1<<26:
        raise ValueError('input outside size bounds')
    def one(p):
        import tempfile
        blob,row=build(data,p)
        with tempfile.TemporaryDirectory() as tmp:
            image=Path(tmp)/'reader'
            dual.standalone.write(image,blob)
            row['decode']=dual.replay(image,data)
        return blob,row
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(one,GRID))
    result=report(data,[r for _,r in entries])
    return entries[result['selected']][0],result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    blob,result=search(args.source.read_bytes(),args.jobs)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(result,indent=2))
