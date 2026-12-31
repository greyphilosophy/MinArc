"""Check charged layouts, bin totals, source pins and standalone receipt."""
import json
import math

from ..vocabulary import audit as prior
from ..suffix import audit as suffix
from ..suffix.runner import cpu
from ..suffix.models import r
from .models import HERE, PLANS, RELABEL, generate

NAMES = ('cross4096',*PLANS)


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def check_bins(groups,row):
    # Row five is the repeat-only subset of row one.
    r.check(len(groups)==7)
    r.check([g[0] for g in groups[:6]]==[9350,21204,37201,65757,245693,13905])
    r.check(all(n>0 and size>=n and math.isfinite(bits) and bits>0 for n,size,bits in groups))
    r.check(groups[5][2]<groups[1][2])
    disjoint = groups[:5]+groups[6:]
    text = row['groups'][0]
    r.check(8*sum(g[1] for g in disjoint)==text['coded'])
    r.check(abs(sum(g[2] for g in disjoint)/8-text['ideal_bytes'])<.0001)


def candidates():
    rows = [x for x in prior.candidates() if x['name']=='cross4096']
    r.check(len(rows)==2 and prior.verify()==rows[0])
    sources = read('sources')
    r.check(list(sources)==list(NAMES+RELABEL))
    for name in NAMES+RELABEL:
        r.check(sources[name]==[r.sha256(s.encode()).hexdigest() for s in generate(name)])
        if name=='cross4096':
            continue
        a,b=read(name)['rows']
        r.check(a['name']==b['name']==name)
        r.check(a['columns'] is True and b['columns'] is False)
        for field in ('forecast','main','groups'):
            r.check(a[field]==b[field])
        if name in RELABEL:
            r.check(read(name)['reused']=='length')
            for key in ('main','forecast','groups'):
                r.check(a[key]==read('length')['rows'][0][key])
        suffix.price(a)
        suffix.price(b)
        rows.extend((a,b))
    r.check(len({r0['sha'] for r0 in rows})==len(rows))
    return rows


def certificate(rows):
    return prior.certificate(rows).replace('Vocabulary','WordRetention')


def verify():
    rows = candidates()
    losses = read('loss')['rows']
    r.check(list(losses)==list(NAMES))
    for row in rows[::2]:
        key = 'length' if row['name'] in RELABEL else row['name']
        check_bins(losses[key],row)
    r.check((HERE/'Prices.lean').read_text()==certificate(rows))
    joint = min((row for row in rows if row['name']=='joint'),key=lambda x:x['total'])
    failed = read('interrupted')
    r.check(failed['sha']==joint['sha'] and failed['status']==-9 and not failed['exact'])
    for name,key in (('joint','activity'),('adaptive','moving')):
        data = read(key)
        r.check(data['forecast']==read(name)['rows'][0]['forecast'])
        m = data['metrics']
        r.check(m['clock']+1 < 2**19)
        r.check(m['clock']==m['hits']+m['accepted']+m['rejected']+m['overlong'])
        r.check(m['clock']-m['overlong']==379205)
        r.check(m['low']+m['mid']+m['high']==m['clock']//4096)
        r.check(m['shifts']>0 and m['peak']<=8192 and m['occupied']<=m['clock']*m['peak'])
    r.check(min(m['low'],m['mid'],m['high'])>0)
    best = min(rows,key=lambda x:x['total'])
    for key in FAILED:
        attempt = read(key)
        r.check(attempt['sha']==best['sha'] and attempt['status']==-9 and not attempt['exact'])
    if best['name']=='cross4096':
        suffix.verify_native(best,prior.read('native'))
    else:
        suffix.verify_native(best,read('native'))
    return best


FAILED = ('retry','second','third')

def ledger():
    keys = [*PLANS,*RELABEL,'loss','activity','moving','interrupted',*FAILED]
    if (HERE/'native.json').exists():
        keys.append('native')
    return {k:cpu(read(k)['cost']) for k in keys}
