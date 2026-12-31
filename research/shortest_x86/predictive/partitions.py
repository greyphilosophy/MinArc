"""Optimize contiguous splits of causal feature values in integer microbits."""
import numpy as np

STEPS = (0,-1,1,-2,2,-4,4,-8,8,-16,16,-32,32,-64,64,-96,96,-128,128)
FEATURES = ('file','bit','prefix','miss pattern','probability','previous probability',
            'previous agreement','history agreement','recent accuracy','position',
            'miss count','file confidence','previous byte','lag agreement',
            'miss confidence','bit confidence','binary predecessor','text predecessor',
            'lag two','lag three','suffix','file bit','xor','sum')


def fit(scores, count):
    n,d = scores.shape
    if (not 1<=count<=n<=256 or d!=len(STEPS) or scores.dtype!=np.int64 or
            scores.min() < -10**14 or scores.max() > 10**14):
        raise ValueError("invalid score grid")
    prefix = np.vstack((np.zeros(d,dtype=np.int64),scores.cumsum(axis=0)))
    # [a,b) is a nonempty segment. Zero step is first and wins equal scores.
    price = prefix[None,:,:]-prefix[:,None,:]
    action = price.argmax(axis=2)
    value = price.max(axis=2)
    best = np.full((count+1,n+1),-(1<<60),dtype=np.int64)
    best[0,0] = 0
    prior = np.zeros_like(best)
    for k in range(1,count+1):
        for b in range(k,n+1):
            options = best[k-1,k-1:b]+value[k-1:b,b]
            j = int(options.argmax())
            best[k,b],prior[k,b] = options[j],j+k-1
        path = []
        b = n
        for depth in range(k,0,-1):
            a = int(prior[depth,b])
            path.append((b,STEPS[action[a,b]]))
            b = a
        # Verify every incoming edge independently, scanning by action
        # instead of segment. Unreachable predecessors stay below -10^18.
        incoming = np.maximum.accumulate(best[k-1,:-1,None]-prefix[:-1],axis=0)
        upper = (incoming+prefix[1:]).max(axis=1)
        path.reverse()
        if (not np.array_equal(upper[k-1:],best[k,k:]) or b!=0 or
                score(scores,path)!=best[k,n]):
            raise ValueError("invalid Bellman bound or witness")
        yield int(best[k,n]),path


def score(table, path):
    start = value = 0
    for end,step in path:
        value += int(table[start:end,STEPS.index(step)].sum())
        start = end
    return value


def candidates(prices):
    prices = np.frombuffer(prices,dtype='<i8').reshape(2,2,len(FEATURES),256,len(STEPS))
    for fold,(train,test) in enumerate(prices):
        for k,feature in enumerate(FEATURES):
            full = train[k]+test[k]
            for (gain,path),(fit_gain,trial) in zip(fit(full,6),fit(train[k],6)):
                yield dict(feature=feature,k=k,fold=fold,path=path,gain=gain,
                           train=fit_gain,holdout=score(test[k],trial),trial=trial)


def shortlist(prices):
    rows = list(candidates(prices))
    # For each depth, select a feature on training only, then test
    # the unrestricted in-sample optimum.
    plans = []
    def add(name,k,fold,path,gain,holdout=None):
        if not any((k,fold,path)==(z['k'],z['fold'],z['path']) for z in plans):
            plans.append(dict(name=name,k=k,fold=fold,path=path,gain=gain,holdout=holdout))
    table = np.frombuffer(prices,dtype='<i8').reshape(2,2,len(FEATURES),256,len(STEPS))
    hist = table.sum(axis=1)
    # Specialize a single exceptional value to avoid pricing a whole tree.
    f,k,x,j = map(int,np.unravel_index(hist.argmax(),hist.shape))
    path = ([(x,0)] if x else [])+[(x+1,STEPS[j])]+([(256,0)] if x<255 else [])
    add('exception',k,f,path,int(hist[f,k,x,j]))
    for depth in range(2,7):
        pool = [z for z in rows if len(z['path'])==depth]
        train = max(pool,key=lambda z:z['train'])
        add(f'train{depth}',train['k'],train['fold'],train['trial'],
            train['train']+train['holdout'],train['holdout'])
        full = max(pool,key=lambda z:z['gain'])
        add(f'full{depth}',full['k'],full['fold'],full['path'],full['gain'])
    return plans, rows
