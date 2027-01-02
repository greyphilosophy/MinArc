"""Raw Calgary profile and forward validation. Requires NumPy and g++."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

import numpy as np

SOURCE = Path(__file__).with_name('dual.cpp')
FILES = 'bib book1 book2 geo news obj1 obj2 paper1 paper2 pic progc progl progp trans'.split()
WIDTHS = [32,64,80,96,104,112,128,160,192,224,245,256]
def warm(data,width):
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'warm'
        subprocess.run(['g++','-std=c++17','-O3','-march=x86-64','-ffp-contract=off',
                        '-DENCODE','-DPROFILE_SECTIONS','-DMODE=1','-DPARALLEL=4',
                        '-DRATE64=2',f'-DEXPERT_WIDTH={width}',f'-DLENGTH={len(data)}',
                        SOURCE,'-o',exe],check=True)
        out=subprocess.run([exe],input=data,capture_output=True,check=True)
        ends=list(map(int,out.stderr.splitlines()))
        if len(ends)!=24 or ends[-1]+4!=len(out.stdout):
            raise ValueError('invalid trace')
        ends[-1]+=4
        return np.diff([0]+ends).tolist()




def sections(data):
    return [data[i*len(data)//24:(i+1)*len(data)//24] for i in range(24)]


def measure(parts, width):
    lengths = set(map(len,parts))
    with tempfile.TemporaryDirectory() as tmp:
        for n in lengths:
            subprocess.run(['g++','-std=c++17','-O3','-march=x86-64','-ffp-contract=off',
                            '-DENCODE','-DMODE=1','-DPARALLEL=4','-DRATE64=2',
                            f'-DEXPERT_WIDTH={width}',f'-DLENGTH={n}',SOURCE,
                            '-o',str(n)],cwd=tmp,check=True)
        return [len(subprocess.check_output([Path(tmp)/str(len(x))],input=x)) for x in parts]


def entropy(x):
    _, n = np.unique(x, return_counts=True)
    p = n/n.sum()
    return float(-p @ np.log2(p))


def profile(data):
    x = np.frombuffer(data,dtype=np.uint8).astype(np.int64)
    # Four-bit projection for lower sampling variance in joint tables.
    z = x % 16
    y,a,b = z[2:],z[1:-1],z[:-2]
    hy = entropy(y)
    h1 = entropy(a*16+y)-entropy(a)
    h2 = entropy(b*256+a*16+y)-entropy(b*16+a)
    mi = lambda t: entropy(t)+hy-entropy(t*16+y)
    # Predictive rank proxy from a two-symbol past/future frequency table.
    q = z % 4
    pairs = q[:-1]*4+q[1:]
    table = np.bincount(16*pairs[:-2]+pairs[2:],minlength=256).reshape(16,16)
    sv = np.linalg.svd(table/table.sum(),compute_uv=False)
    # Residuals of a frozen first-half conditional mean, evaluated on the second.
    split = len(y)//2
    pred = (np.bincount(a[:split],weights=y[:split],minlength=16)+7.5)/(
        np.bincount(a[:split],minlength=16)+1)
    e = y[split:]-pred[a[split:]]
    e -= e.mean()
    features = dict(byte_entropy=entropy(x), h1=h1,h2=h2,
                    states=2**(entropy(a*16+b)), rank_proxy=float(sv.sum()**2/(sv@sv)),
                    interaction=h1-h2-mi(b), context_gain=hy-h1,
                    drift=entropy(x)-np.mean([entropy(p) for p in np.array_split(x,4)]),
                    residual_lag=float(e[1:]@e[:-1]/max(1.,e@e)))
    for lag in (1,2,4,8,16,32,64):
        u,v = z[:-lag],z[lag:]
        features[f'mi{lag}'] = entropy(u)+entropy(v)-entropy(u*16+v)
    return {k:round(float(v),7) for k,v in features.items()}


def evaluate(profiles, costs):
    # Fit on the first eight only. Fixed test predictions need no test costs.
    train = 8
    x = np.array([[p[k] for k in sorted(p)] for p in profiles])
    x = x/np.maximum(x[:train].std(axis=0),1e-8)
    costs = np.asarray(costs)
    fixed = costs[:train].sum(axis=0).argsort(kind='stable')
    def nearest(target):
        distance = ((x[:train]-target)**2).sum(axis=1)
        near = distance.argsort(kind='stable')[:3]
        return costs[near].sum(axis=0).argsort(kind='stable')
    # For lagged predictions, train on transitions 0->1 through 6->7.
    def lagged(target):
        near = ((x[:train-1]-target)**2).sum(axis=1).argsort(kind='stable')[:3]
        return costs[near+1].sum(axis=0).argsort(kind='stable')
    orders = {'fixed':[fixed]*(len(x)-train),
              'same_section':[nearest(t) for t in x[train:]],
              'previous_section':[lagged(t) for t in x[train-1:-1]]}
    # Online counterfactual. All widths keep training in parallel.
    orders['trailing3'] = [costs[i-3:i].sum(axis=0).argsort(kind='stable')
                           for i in range(train,len(costs))]
    test = costs[train:]
    floor = test.min(axis=1)
    report = dict(oracle_bytes=int(floor.sum()))
    for name,order in orders.items():
        ranked = np.take_along_axis(test,np.array(order),axis=1)
        report[name] = dict(first_widths=[WIDTHS[o[0]] for o in order],
                            bytes=int(ranked[:,0].sum()),
                            regret=int((ranked[:,0]-floor).sum()),
                            top3_regret=int((ranked[:,:3].min(axis=1)-floor).sum()),
                            hits=int((ranked[:,0]==floor).sum()))
    return report


def report(root, measured, continuous):
    inputs = {name:(root/name).read_bytes() for name in FILES}
    parts = sections(inputs['book1'])
    profiles = [profile(x) for x in parts]
    prices = np.array(measured).T.tolist()
    carried = np.array(continuous).T.tolist()
    return dict(files={n:dict(size=len(x),sha256=hashlib.sha256(x).hexdigest(),
                              profile=profile(x)) for n,x in inputs.items()},
                widths=WIDTHS,section_lengths=list(map(len,parts)),profiles=profiles,
                stream_bytes=prices,held_out=evaluate(profiles,prices),
                carried_bytes=carried,continuous=evaluate(profiles,carried))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    parts=sections((args.root/'book1').read_bytes())
    with ThreadPoolExecutor(args.jobs) as pool:
        measured=list(pool.map(lambda w:measure(parts,w),WIDTHS))
        continuous=list(pool.map(lambda w:warm(b"".join(parts),w),WIDTHS))
    print(json.dumps(report(args.root,measured,continuous),indent=2))
