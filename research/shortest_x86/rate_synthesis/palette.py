"""Directly derive shared learning-rate groups from the backward sweep."""
from synth import *
def solve_palette(values,h):
    G=[round(x*1024) for x in values]
    h=round(h*1024)
    def group(a,b):
        # Difference cost(a)-cost(b)=(a-b)*(g+h*(a+b-16)).
        qs=[a if g+h*(a+b-16)>=0 else b for g in G]
        cost=sum((q-8)*(g+h*(q-8)) for q,g in zip(qs,G))
        return cost,a,b,qs
    cost,a,b,qs=min(group(a,b) for a in range(17) for b in range(a,17))
    return dict(G=G,h=h,a=a,b=b,q=qs,cost=cost)
def candidates():
    g=json.loads(P('gradient.json').read_text())
    for axis,h in [('rows',20),('matrix',2),('matrix',4),('rows',12)]:
        values=g['rows'] if axis=='rows' else sum(g['gradient'],[])
        yield dict(name='tie'+axis+str(h),axis=axis,palette=solve_palette(values,h))
def compile_palette(s,plan):
    p=plan['palette']
    a,b=p['a'],p['b']
    def bitset(arr):return sum(int(x!=a)<<j for j,x in enumerate(arr))
    if plan['axis']=='matrix':
        masks=[bitset(p['q'][k::17]) for k in range(17)]
        declaration='static const unsigned short groups[]={'+','.join(map(str,masks))+'};'
        word='groups[k]'
    else:
        declaration=''
        word=str(bitset(p['q']))+'u'
    s=replace(s,'        float e=(float(y)',declaration+'\n        float e=(float(y)')
    s=replace(s,'18.f/(16*(1<<RATE))','18.f/(128*(1<<RATE))')
    return replace(s,'rows[j][k]+=e*features[k];',f'rows[j][k]+=e*({a}+(({word}>>j)&1u)*{b-a})*features[k];')
if __name__=='__main__':batch('shared',list(candidates()),2)
