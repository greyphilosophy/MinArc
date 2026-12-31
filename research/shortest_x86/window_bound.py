"""Instruction-budget exclusions by exact byte-window inventory.

An observation is a k-byte word, not its hash. For the fallthrough VM count
only words lacking period 4. They cannot occur wholly inside repeated fills.
For k>=9, they cannot occur inside an ordinary <=8-byte emission either.
Remaining occurrences are internal to code copies or straddle a boundary.
"""
from pathlib import Path
import subprocess
from frontier import HERE,r
from reachability import save


def inventory(work,target):
    subprocess.run(['g++','-O3','-std=c++17',HERE/'window_inventory.cpp','-o','windows'],
                   check=True,cwd=work)
    out=subprocess.check_output(['./windows'],input=target,cwd=work)
    rows=[tuple(map(int,line.split())) for line in out.splitlines()]
    if [k for k,a,b in rows]!=list(range(1,25)) or any(
            not 0<=b<=a<=max(0,len(target)-k+1) for k,a,b in rows):
        raise ValueError('window counts')
    return rows


def exclusions(counts,limit):
    # All code lengths <=limit. For a nonempty output, at least one block.
    if limit<0:raise ValueError('limit')
    bounds=[]
    for k,_,d in counts:
        if k<9:continue
        capacity=max(0,limit-k+1)
        fuel=max(0,(d-capacity-1)//(k-1)+1)
        bounds.append(dict(k=k,windows=d,initial=capacity,through_fuel=fuel))
    return max(bounds,key=lambda b:b['through_fuel'])


def storage(counts,fuel):
    if fuel<1:raise ValueError('positive fuel')
    bound=0
    for k,_,d in counts:
        if k<9:continue
        rest=d-(fuel-1)*(k-1)
        if rest>0:bound=max(bound,rest+k-1)
    return bound


def demo(work,target,limit=572971):
    t=r.clock()
    rows=inventory(work,target)
    bound=exclusions(rows,limit)
    f=bound['through_fuel']
    budgets={str(b):storage(rows,b) for b in sorted({64,10000,100000,200000,f,f+1}) if b}
    return dict(target=r.digest(target),profile='fallthrough-intel-scalar-v1',max_bytes=limit,
                counts=rows,bound=bound,min_code=budgets,
                memory=[ledger(rows,limit,w) for w in [8,16,32,64]],timing=r.elapsed(t))


def ledger(counts,limit,word=64,extra=0):
    """Necessary credits under the more general memory history contract.

    A fresh arbitrary word supplies at most word+1-k interior windows.
    Two boundaries suffice to splice a block into a contiguous array.
    A direct copy from a known substring needs only those two boundaries.
    Other sources (OS constants, initial registers, runtime inputs, etc.)
    must be charged as extra distinct words or paid events.
    """
    if min(limit,word,extra)<0:raise ValueError('negative width or budget')
    options=[]
    for k,_,d in counts:
        if k<9:continue
        fresh=max(0,d-max(0,limit+1-k)-extra)
        cost=max(0,word+1-k)+2*(k-1)
        options.append(dict(k=k,credits=fresh,width=word,max_per_event=cost,
                            necessary_events=(fresh+cost-1)//cost))
    return max(options,key=lambda row:row['necessary_events'])


if __name__=='__main__':
    import sys
    folder=Path(sys.argv[1])
    result=demo(folder,(folder/'target').read_bytes())
    print(result)
    save(folder/'windows.json',result)
