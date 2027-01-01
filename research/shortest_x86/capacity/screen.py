"""Integer scaling fits for prioritization only. No fit is a pruning proof."""
from .models import tied, SCALES as WIDTHS
from ..suffix.screen import compile_model, signals, r
import json
import subprocess
from decimal import Decimal



def screen(w,path):
    w.mkdir()
    signals(path)
    rows = []
    for width in WIDTHS:
        rows.append(probe(w,path,width))
        (w/'screen.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows


def probe(w,path,width):
    start = r.clock()
    compile_model(w,width,tied)
    out = subprocess.check_output([w/'probe',path,'524288']).split()
    loss = int(Decimal(out[0].decode())*1000000)
    print(width,loss,flush=True)
    return dict(width=width,loss=loss,cost=r.elapsed(start))


def refinement(w,path,rows):
    result = [probe(w,path,n) for n in refine(rows)]
    (w/'extra.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def fit(ys):
    """Anchor on endpoints and minimize absolute integer interpolation error."""
    if len(ys)<2 or any(type(v) is not int or v<0 for v in ys):
        raise ValueError("invalid observations")
    n = len(ys)-1
    axes = [[2**i-1 for i in range(n+1)],list(range(n+1)),
            [2**n-2**(n-i) for i in range(n+1)]]
    errors = []
    for axis in axes:
        predictions = [((axis[-1]-x)*ys[0]+x*ys[-1])//axis[-1] for x in axis]
        errors.append(sum(abs(a-b) for a,b in zip(predictions,ys)))
    model = min(range(3),key=errors.__getitem__)
    return dict(model=model,axis=["width","log2","reciprocal"][model],errors=errors)


def refine(rows):
    """Return unpriced integer midpoints adjacent to the best measured width."""
    if [x['width'] for x in rows]!=WIDTHS:
        raise ValueError("incomplete width sweep")
    i = min(range(len(rows)),key=lambda k:rows[k]['loss'])
    return [(WIDTHS[j]+WIDTHS[i])//2 for j in (i-1,i+1) if 0<=j<len(rows)]
