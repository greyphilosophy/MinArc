"""Rebuild the signed-gain and combined finite price witnesses."""
import json
from .local_audit import HERE, price, require, certify as prior
from .amplitude import best


def certify(data):
    local=json.loads((HERE/'local.json').read_text())
    require(prior(local)==(HERE/'LocalPrices.lean').read_text())
    fixed=json.loads((HERE/'results.json').read_text())
    hidden=json.loads((HERE/'hidden.json').read_text())
    require(set(data)==set(local))
    lines=['import Amplitude','import LocalPrices','namespace MinArc.Spectral.Hidden','']
    for name in sorted(data):
        fit=data[name]
        require(all(fit[k]==local[name][k] for k in ('bins','decisions')))
        rows=fit['rows']
        require([r['mask'] for r in rows]==list(range(8)))
        control=fixed[name][0]
        require(all(rows[0][k]==control[k] for k in ('sha','total','stream')))
        for r in rows:
            require(r['selector']==(7 if r['mask'] else 0))
            require(r['header']==control['header'])
            require(r['stream']>4 and r['reader']>0 and len(bytes.fromhex(r['sha']))==32)
            require(sum(r[k] for k in ('reader','header','selector','stream'))==r['total'])
        for r in (rows[0],best(rows)):
            require(r['output']==control['output'] and r['seconds']>0)
        lines.append(f'def {name}Amplitude : List Price := [')
        lines.append(',\n'.join('  '+price(r) for r in rows[1:])+']')
        group=fixed[name]+hidden[name]['rows'][1:]+local[name]['rows'][1:]+rows[1:]
        require(len(group)==29)
        combined=min(group,key=lambda r:r['total'])
        for tag,menu,win in [('gain',name+'Amplitude',best(rows)),
                 ('allGain',f'({name} ++ {name}Layers ++ {name}Local ++ {name}Amplitude)',combined)]:
            key=f'{name}_{tag}'
            lines.append(f'def {key} : Price := {price(win)}')
            lines.append(f"theorem {key}_min : {key} ∈ {menu} ∧ total {key} = {win['total']} ∧")
            lines.append(f'    (∀ x ∈ {menu}, total {key} ≤ total x) := by')
            lines.append(f'  exact ⟨by decide, rfl, (minimum {key} {menu} (by decide)).2⟩')
        lines.append('')
        print(name,'gain',best(rows)['total'],'combined',combined['total'])
    return '\n'.join(lines+['end MinArc.Spectral.Hidden',''])


def check_histograms(data,stats):
    require(set(data)==set(stats))
    for name,r in stats.items():
        require(r['policy']==best(data[name]['rows'])['mask'])
        require(len(r['counts'])==5 and min(r['counts'])>=0)
        require(sum(r['counts'])==data[name]['decisions'])
        require(0<=r['changed']<=r['proposed']<=data[name]['decisions'])


if __name__=='__main__':
    data=json.loads((HERE/'amplitude.json').read_text())
    check_histograms(data,json.loads((HERE/'gains.json').read_text()))
    require(certify(data)==(HERE/'AmplitudePrices.lean').read_text())
