"""Use completed trials, including losses, to calibrate the next nomination."""
import json
import resource
from .search import BASE, PLANS, audit, bench, compile_plan, r
from ..suffix.runner import cpu


def nominate(first):
    # Forecast errors and packed overhead are observed separately. A previous
    # trial at the same tap count is the nearest available training example.
    rows=first['rows']
    best={name:min((x for x in rows if x['name']==name),key=lambda x:x['total'])
          for name in first['chosen']}
    scale=r.N/(8*first['bits']*len(first['offsets']))
    losses=first['losses']
    def prediction(name):
        return (sum(losses[name])-sum(losses[BASE]))*scale
    prices={x['name']:cpu(x['pair_cost']) for x in rows if 'pair_cost' in x}
    candidates={}
    for name,(op,tap) in PLANS.items():
        # A one-tap model inverse(map(last)) with equality confidence
        # is exactly raw-1. Neither mapped copy needs a second full build.
        if name in best or tap==1:
            continue
        prior=f'raw-{tap}'
        residual=best[prior]['main']-best[BASE]['main']-prediction(prior)
        overhead=best[prior]['packed']-best[BASE]['packed']
        # Estimate extra map cost from the observed extra work of a second tap.
        unit=max(0,best['raw-2']['packed']-best['raw-1']['packed'])
        extra=first['work'][name]-first['work'][prior]
        seconds=prices[prior]+extra*max(0,prices['raw-2']-prices['raw-1'])
        delta=prediction(name)+residual+overhead+extra*unit
        candidates[name]=dict(predicted_bytes=delta,seconds=seconds,
                              priority=delta+seconds/60)
    return sorted(candidates,key=lambda k:candidates[k]['priority']),candidates


def extend(w,seed,cal,path):
    t=r.clock()
    first=json.loads((w/'report.json').read_text())
    selected,estimates=nominate(first)
    bench.run(w/'followup',seed,cal,path,selected,compiler=compile_plan)
    batch=json.loads((w/'followup/results.json').read_text())
    for row in batch['rows']:
        audit.price(row)
    rows=first['rows']+batch['rows']
    winner=min(rows,key=lambda row:row['total'])
    folder='followup' if winner in batch['rows'] else 'full'
    image=(w/folder/'winner.run').read_bytes()
    r.check(r.sha256(image).hexdigest()==winner['sha'] and len(image)==winner['total'])
    (w/'winner.run').write_bytes(image)
    receipt=dict(selected=selected,estimates=estimates,batch=batch,winner=winner['sha'],
                 total_cost=r.elapsed(t),peak_child_kib=resource.getrusage(-1).ru_maxrss)
    (w/'feedback.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return winner
