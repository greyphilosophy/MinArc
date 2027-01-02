"""Joint cached-forecast experiment. No native reader price is assumed."""
from .diagnose import BINS, N, ORDER, UNIT, replay, require, t

FEATURES = ('history12','long20','skip','phase','match24')
EXPECTED = {
    4: (1191597,72440,63652188925867,492970),
    12: (1162617,70694,62547020749018,492968),
}


def analyze(raw, count=12):
    wrong,severe,oracle,history = EXPECTED[count]
    require(raw['oracle']==oracle and len(raw['groups'])==192)
    require(len(raw['plans'])==37 and raw['plans'][0][:2]==[493002,66169549760204])
    require(raw['plans'][32][0]==history)
    require(len(raw['removed'])==12 and len(raw['extra'])==5)
    require(all(0<=v<=raw['plans'][0][1] for v in raw['removed']+raw['extra']))
    require(max(raw['extra'])<=oracle-raw['expanded']<=sum(raw['extra']))
    require(0<=raw['expanded']<=oracle)
    groups = []
    for i,(events,miss,rare,charge) in enumerate(raw['groups']):
        require(0<=rare<=miss<=events and 0<=charge<=oracle)
        groups.append(dict(file=ORDER[i//16],spread=BINS[i//4%4],previous_errors=i%4,
                           events=events,wrong=miss,severe=rare,wrong_q24=charge))
    require([sum(g[k] for g in groups) for k in ('events','wrong','severe')]==[N,wrong,severe])
    require(sum(g['wrong_q24'] for g in groups)==(39057695632520 if count==4 else 38050969507353))
    base=raw['plans'][0]
    plans=[]
    for code,(main,q,shared,changed) in enumerate(raw['plans']):
        require(0<=shared<=q<=main*UNIT and 0<=changed<=N)
        require(q>=raw['expanded'])
        enabled=[n for i,n in enumerate(FEATURES) if code & (1<<i)] if code<32 else [FEATURES[code-32]]
        plans.append(dict(code=code,gated=code<32,features=enabled,main=main,
                          changed=changed,charge_q24=q,shared_gain_q24=base[2]-shared,
                          other_gain_q24=base[1]-q-(base[2]-shared),
                          stream_savings=base[0]-main,with_fixed_and_id=main+61370,
                          max_packed_to_win=507768-main))
    require(plans[0]['changed']==0)
    return dict(forecasts=count,coded=N,wrong=wrong,severe=severe,
                removal_penalty_q24=dict(zip(list(t.SIZES)[:count],raw['removed'][:count],strict=True)),
                extra_gain_q24=dict(zip(FEATURES,raw['extra'],strict=True)),
                frozen_charge_q24=oracle,expanded_charge_q24=raw['expanded'],
                expanded_floor=(raw['expanded']+UNIT-1)//UNIT,
                best_gated=min(plans[:32],key=lambda p:p['main']),
                best_equal_reader=min(plans,key=lambda p:p['main']),
                plans=plans,groups=groups)


def run(cache):
    return analyze(replay(cache,'joint.cpp'))
