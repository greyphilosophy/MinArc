"""Active-width experiments and encoder-only diagnostics."""
import json
from pathlib import Path
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from . import dual

PLANS = [(4,256,2,0),(4,64,2,0),(4,104,2,0),(32,27,7,12)]
BLOCKS = (4096,16384,32768)


def run(data, plan):
    k,w,r,m,b,decay = plan
    return dual.build_plan(data,str(plan),(1,k,w),verify=True,
                           rate64=r,differ=m,block=b,decay=decay)


def menu():
    bases=(PLANS[0],PLANS[-1])
    return ([(*p,0,False) for p in PLANS] +
            [(*p,b,False) for p in bases for b in BLOCKS] +
            [(*p,16384,t) for t in (True,2,3) for p in bases])


def trace(data):
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'trace'
        subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-march=x86-64',
                        '-DENCODE','-DSAT_TRACE','-DMODE=1','-DPARALLEL=4',
                        '-DEXPERT_WIDTH=256',f'-DLENGTH={len(data)}',dual.SOURCE,
                        '-o',exe],check=True)
        raw=subprocess.run([exe],input=data,capture_output=True,check=True)
    return raw


def analyze(raw,n):
    start=offset=0
    previous=None
    rows=[]
    for i in range(1,25):
        end=i*n//24
        count=(end+63)//64-(start+63)//64
        samples=np.frombuffer(raw.stderr,np.float32,count*2048,offset).reshape(count,2,4,256)
        offset+=count*8192
        loss,short,old=np.frombuffer(raw.stderr,np.float64,3,offset)
        offset+=24
        ranks=[]
        redundancies=[]
        for x in samples[:,0].astype(float).transpose(1,0,2):
            x=x-x.mean(axis=0)
            cov=x.T@x
            ranks.append(np.trace(cov)**2/max(1e-25,(cov*cov).sum()))
            inv=np.maximum(np.diag(cov),1e-20)**(-.5)
            corr=cov*inv[:,None]*inv
            redundancies.append(abs(corr[np.triu_indices(256,1)]).mean())
        g=samples[:,1].astype(float).reshape(count,-1)
        mean=g.mean(axis=0)
        cosine=None if previous is None else float(mean@previous/max(1e-20,np.linalg.norm(mean)*np.linalg.norm(previous)))
        previous=mean
        bits=8*(end-start)
        rows.append(dict(gradient_rms=float(np.sqrt((g*g).mean())),alignment=cosine,
                         rank=float(np.mean(ranks)),redundancy=float(np.mean(redundancies)),
                         bits_per_output_update=(old-loss)/(bits*1024),
                         logloss=loss/bits,tail_bits_per_dimension=(short-loss)/(4*192)))
        start=end
    if offset!=len(raw.stderr):
        raise ValueError('trace misalignment')
    return rows


def compare(rows,ledger):
    # Positive gap means independently trained 256 was cheaper than 64.
    widths=ledger['widths']
    gap=np.array([r[widths.index(64)]-r[widths.index(256)] for r in ledger['carried_bytes']])
    results={}
    for key in rows[0]:
        x=np.array([r[key] for r in rows[1:-1]])
        y=gap[2:]
        # Calibrate on sections 2..7 predicting 3..8. Evaluate 9..24.
        mu=x[:6].mean()
        scale=max(1e-20,x[:6].std())
        z=(x-mu)/scale
        slope=z[:6]@y[:6]/6
        pred=y[:6].mean()+z[6:]*slope
        results[key]=dict(correct=int(((pred>0)==(y[6:]>0)).sum()),
                          regret=int(np.where(pred>0,np.maximum(-y[6:],0),np.maximum(y[6:],0)).sum()))
    return results


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('book1',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    data=args.book1.read_bytes()
    ledger=json.loads(Path(__file__).with_name('profiles-book1.json').read_text())
    if dual.sfx.sha(data)!=ledger['files']['book1']['sha256']:
        parser.error('expected the raw Calgary book1 file')
    raw=trace(data)
    signals=analyze(raw,len(data))
    with ThreadPoolExecutor(args.jobs) as pool:
        rows=list(pool.map(lambda p:run(data,p)[1],menu()))
    if len(raw.stdout)!=rows[0]['stream']:
        raise ValueError('trace stream size mismatch')
    print(json.dumps(dict(signals=signals,forecast=compare(signals,ledger),rows=rows),indent=2))
