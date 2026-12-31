"""Cross the best alternative post-mixers with the best record schedules."""
import json
import subprocess
import sys
from pathlib import Path

from .global_fit import configure, DEFAULT

GROUPS = ("grid", "large", "rf28", "rf64")
from .build import bank, link, r, setup
from .search import source


def shortlist(main,groups):
    # Take two distinct non-control models and one schedule per record run.
    models=sorted(range(1,len(main)//2),
                  key=lambda i:min(x['total'] for x in main[2*i:2*i+2]))[:2]
    records={name:min(report['rows'],key=lambda row: row['total'])
             for name,report in groups.items()}
    return [(i,name,records[name]) for i in models for name in (*GROUPS, "global", "pool")]


def cross(w,root,cache,seed,cal):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    main=json.loads((root/'trials/results.json').read_text())['rows']
    r.check(len(main)==18)
    groups={name:json.loads((root/name/'combined.json').read_text()) for name in GROUPS}
    groups['global']=json.loads((root/'global/global.json').read_text())
    groups["pool"]=json.loads((root/"pool/pool.json").read_text())
    best=float('inf')
    report=dict(rows=[])
    last=None
    for i,name,choice in shortlist(main,groups):
        ref=main[2*i]
        src=source(ref['plan'])
        if i!=last:
            r.measure(w,cache,src,r.N)
            r.check(r.sha256((w/'forecast').read_bytes()).hexdigest()==ref['trace'])
            last=i
        index=choice.get('index',4)
        schedule=groups['rf64' if name=='global' else name]['schedules'][index]
        order=choice.get('order',64 if name in ('large','rf64','pool') else 28)
        params=groups[name]['params'] if name=='pool' else choice.get('params',DEFAULT)
        header=configure(w,schedule,params,order)
        data=bank.stream(w,(0,0,0),(cal/'geo').read_bytes(),header)
        r.check(len(data)==choice['geo'])
        for columns in (True,False):
            elf,row=link(w,data+packet[-496323-22826:],columns,src)
            r.check(row['main']==ref['main'])
            report['rows'].append(dict(row,model=i,group=name,index=index,plan=ref['plan']))
            if len(elf)<best:
                best=len(elf)
                (w/'winner.run').write_bytes(elf)
            print(name,i,row,flush=True)
        report['cost']=r.elapsed(start)
        (w/'cross.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    cross(*(Path(x).resolve() for x in sys.argv[1:]))
