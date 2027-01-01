"""Check receipt consistency and produce the exact finite cost statements."""
import json
import re
from .experiment import HERE, MODES, TARGET, base


def require(condition):
    if not condition:
        raise ValueError('invalid mixed-run receipt')


def certificate(report):
    require(set(report)=={'posterior','clocks'})
    groups=[report[key] for key in ('posterior','clocks')]
    for group in groups:
        require([r['mode'] for r in group] == [None]+[list(m) for m in MODES])
    rows=groups[0]+groups[1]
    require(rows[0]['forecast']==base.PIN)
    require(groups[1][0]['forecast']=='27f88b86e981ed164720d49aaf0d352e69457f38a1e51d94bd36566d7c7a3527')
    require(len({r['forecast'] for r in rows})==len(rows))
    lines=['-- Generated from results.json by mixed_runs.certificate.',
           'namespace MixedRunPrices']
    totals, mixed = [], []
    seen=set()
    for i,r in enumerate(rows):
        require([im['columns'] for im in r['images']]==[False,True])
        require(re.fullmatch('[0-9a-f]{64}',r['forecast']))
        for j,im in enumerate(r['images']):
            require(im['main']==r['main'] and im['geo']==42267)
            require(im['sha'] not in seen and re.fullmatch('[0-9a-f]{64}',im['sha']))
            seen.add(im['sha'])
            parts=[im['main'],im['geo'],im['packed'],849,18253]
            require(all(type(x) is int and x>0 for x in parts))
            require(im['total']==sum(parts))
            lines.append(f"theorem cost{i}_{j} : {' + '.join(map(str,parts))} = {sum(parts)} := by decide")
            totals.append(sum(parts))
            if r['mode'] and r['mode'][0]!=r['mode'][1]:
                mixed.append(sum(parts))
        if 'native' not in r:
            require(i>=len(groups[0]) and r['mode'] is not None)
            continue
        native=r['native']
        require(native['output']==TARGET and native['size']==3141622)
        require(native['sha']==min(r['images'],key=lambda x:x['total'])['sha'])
        require(native['peak_kib']>0 and native['cost']['wall']>0)
    require(rows[0]['native']['sha']=='0d72f4026c87c51882679145947c9535ca1a2ef82acf39600f367af0310e0918')
    require(groups[1][0]['native']['sha']=='6ff2e61769eaaad7994e33b45317cc351483ea3e6aaa0ff0d94305070b3177d8')
    for group in groups:
        def best(row):
            return min(im['total'] for im in row['images'])
        differing=[r for r in group[1:] if r['mode'][0]!=r['mode'][1]]
        require('native' in min(differing,key=best))
        require('native' in min(group,key=best))
    menus=[('allBuilds',totals),('mixed',mixed),('posterior',totals[:10]),
           ('clocks',totals[10:]),('posteriorMixed',mixed[:6]),('clocksMixed',mixed[6:])]
    for name,prices in menus:
        best=min(prices)
        lines.extend([f'def {name} : List Nat := {prices}',
                      f'theorem {name}Minimum : {best} ∈ {name} ∧',
                      f'    {name}.all (fun n => {best} ≤ n) = true := by decide'])
    return '\n'.join(lines+['end MixedRunPrices',''])


if __name__=='__main__':
    print(certificate(json.loads((HERE/'results.json').read_text())),end='')
