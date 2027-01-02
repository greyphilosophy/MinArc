"""Forward peak survival and paired information gain on trusted local traces."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from .local import descriptor, HERE
from .audit import require

POLICIES=('teacher','energy','repeat','earned','both','invert_all','silence_reversals',
          'invert_reversals','signed_score','rotate_phase')
FILES={'book1':0,'obj2':11,'pic':13}


def survival(prefix,span,center=None):
    import numpy as np
    # Only compare consecutive disjoint windows. Ignore the incomplete tail.
    slots=prefix[span-1::span].astype(np.int64)
    diff=np.diff(slots,axis=0,prepend=np.zeros_like(slots[:1]))
    coords=(diff+2**31)%2**32-2**31
    if center is not None:
        # Subtract the local residual mean from the signal before projection.
        # Integer numerators cancel exact DC even on partial wave cycles.
        residual,bins=center
        width=span*64
        count=len(coords)
        sums=residual[:count*width].reshape(count,width).sum(axis=1)
        from .spectrum import WAVE
        grid=np.arange(4096,dtype=np.int64)
        columns=np.array([[WAVE[int(i)] for i in (grid*k//256+shift)%16]
                          for k in bins for shift in (0,4)]).T
        weights=columns.reshape(-1,width,len(bins),2).sum(axis=1)
        pattern=weights[np.arange(count)%len(weights)]
        coords=(coords*width-pattern*sums[:,None,None]).astype(np.float64)
    power=(coords*coords).sum(axis=2)
    peaks=power.argmax(axis=1)
    peaks[power.max(axis=1)==0]=-1
    pairs={}
    for lag in (1,2,4,8):
        a,b=peaks[:-lag],peaks[lag:]
        live=a>=0
        matches=live & (a==b)
        # A future silent window is a miss. Marginal independence reference
        # uses the same population of live starting windows.
        h=np.bincount(a[live],minlength=power.shape[1])
        k=np.bincount(b[live & (b>=0)],minlength=power.shape[1])
        ix=np.flatnonzero(matches)
        dot=(coords[ix,a[ix]]*coords[ix+lag,b[ix]]).sum(axis=1)
        pairs[str(lag)]=dict(starts=int(live.sum()),matches=int(matches.sum()),
                             aligned=int((dot>0).sum()),independent_numerator=int(h@k))
    return pairs


def collect(work,name,raw,path):
    import numpy as np
    lines=raw.decode().splitlines()
    decisions,skip=map(int,lines[0].split())
    policies={}
    for key,line in zip(POLICIES,lines[1:1+len(POLICIES)],strict=True):
        size,gain=line.split()
        policies[key]=dict(stream=int(size),bits=float(gain))
    bins={}
    start=1+len(POLICIES)
    transitions={label:dict(zip(('negative','zero','positive'),map(int,line.split()),strict=True))
                 for label,line in zip(('positive','negative','zero'),lines[start:start+3],strict=True)}
    for line in lines[start+3:]:
        k,frames,pos,neg,gain=line.split()
        bins[k]=dict(frames=int(frames),positive=int(pos),negative=int(neg),bits=float(gain))
    prefix=np.fromfile(work/name,dtype='<u4').reshape(decisions//64,len(bins),2)
    trace=np.fromfile(path,dtype='<u4')
    scale=65536 if name=='pic' else 32768
    residual=(trace>>24).astype(np.int64)*scale-(trace&65535)
    center=(residual,list(map(int,bins)))
    return dict(decisions=decisions,implied=skip,policies=policies,bins=bins,
                transitions=transitions,
                centered={str(64*n):survival(prefix,n,center) for n in (1,4,16)},
                persistence={str(64*n):survival(prefix,n) for n in (1,4,16)})


def run(cache,local,work):
    fits=json.loads((HERE/'local.json').read_text())
    subprocess.run(['g++','-O3','-I',local/'model',HERE/'persistence.cpp','-o',work/'probe'],check=True)
    data={}
    for name,i in FILES.items():
        spec=int.from_bytes(descriptor(fits[name]['bins'],7),'little')
        path=local/'pixels' if i==13 else cache/name/'cold'
        with path.open('rb') as f:
            raw=subprocess.check_output([work/'probe',str(i),str(spec),name],cwd=work,stdin=f)
        data[name]=collect(work,name,raw,path)
    return data


def audit(data):
    import math
    fits=json.loads((HERE/'local.json').read_text())
    require(set(data)==set(FILES))
    for name,r in data.items():
        fit=fits[name]
        require(r['decisions']==fit['decisions'] and r['implied']==(8064 if name=='obj2' else 0))
        policies=r['policies']
        require(set(policies)==set(POLICIES) and policies['teacher']['bits']==0)
        for label,index in [('teacher',0),('energy',7)]:
            require(policies[label]['stream']==fit['rows'][index]['stream'])
        require(all(x['stream']>4 and math.isfinite(x['bits']) for x in policies.values()))
        require(set(map(int,r['bins']))==set(fit['bins']+[16,32,64,128,256,512,768,1024]))
        for b in r['bins'].values():
            require(0<=b['positive']+b['negative']<=b['frames']<=r['decisions']//64)
        transitions=r['transitions']
        require(set(transitions)=={'negative','positive','zero'})
        for row in transitions.values():
            require(set(row)=={'negative','zero','positive'} and min(row.values())>=0)
        require(sum(sum(row.values()) for row in transitions.values())<=3*(r['decisions']//64-2))
        for field in ('persistence','centered'):
            check_pairs(r[field],r['decisions'])
        print(name,'bits versus teacher', {k:round(v['bits'],4) for k,v in policies.items()})


def check_pairs(pairs,decisions):
    require(set(pairs)=={'64','256','1024'})
    for width,table in pairs.items():
        require(set(table)=={'1','2','4','8'})
        for lag,v in table.items():
            n=v['starts']
            require(0<=v['aligned']<=v['matches']<=n<=decisions//int(width)-int(lag))
            require(0<=v['independent_numerator']<=n*n)


if __name__=='__main__':
    if len(sys.argv)==1:
        audit(json.loads((HERE/'persistence.json').read_text()))
    else:
        cache,local,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
        with tempfile.TemporaryDirectory() as d:
            data=run(cache,local,Path(d))
        audit(data)
        out.write_text(json.dumps(data,indent=2)+'\n')
