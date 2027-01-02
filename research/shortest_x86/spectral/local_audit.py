"""Check the complete trailing-window menu and generate price certificates."""
import json
from .hidden_audit import HERE, require, price, certify as prior
from .local import finalists


def certify(data):
    hidden=json.loads((HERE/'hidden.json').read_text())
    require(prior(hidden)==(HERE/'HiddenPrices.lean').read_text())
    fixed=json.loads((HERE/'results.json').read_text())
    require(set(data)==set(hidden))
    lines=['import Local','import HiddenPrices','namespace MinArc.Spectral.Hidden','']
    for name in sorted(data):
        fit=data[name]
        require(all(fit[k]==hidden[name][k] for k in ('bins','decisions')))
        rows=fit['rows']
        require([r['mask'] for r in rows]==list(range(8)))
        control=fixed[name][0]
        require(all(rows[0][k]==control[k] for k in ('sha','total','stream')))
        for r in rows:
            require(r['selector']==(7 if r['mask'] else 0))
            require(r['header']==control['header'])
            require(r['stream']>4 and r['reader']>0 and len(bytes.fromhex(r['sha']))==32)
            require(sum(r[k] for k in ('reader','header','selector','stream'))==r['total'])
        for r in finalists(rows):
            require(r['output']==control['output'] and r['seconds']>0)
        local=rows[1:]
        multi=[r for r in local if r['mask'].bit_count()>1]
        for tag,group in [('Local',local),('Multi',multi)]:
            lines.append(f'def {name}{tag} : List Price := [')
            lines.append(',\n'.join('  '+price(r) for r in group)+']')
        all_rows=fixed[name]+hidden[name]['rows'][1:]+local
        for tag,menu,group in [('local',name+'Local',local),('multi',name+'Multi',multi),
                ('union',f'({name} ++ {name}Layers ++ {name}Local)',all_rows)]:
            win=min(group,key=lambda r:(r['total'],r['stream'],r['mask']))
            key=f'{name}_{tag}'
            lines.append(f'def {key} : Price := {price(win)}')
            lines.append(f"theorem {key}_min : {key} ∈ {menu} ∧ total {key} = {win['total']} ∧")
            lines.append(f'    (∀ x ∈ {menu}, total {key} ≤ total x) := by')
            lines.append(f'  exact ⟨by decide, rfl, (minimum {key} {menu} (by decide)).2⟩')
        lines.append('')
        print(name,'multiscale',min(r['total'] for r in multi),'combined',win['total'])
    return '\n'.join(lines+['end MinArc.Spectral.Hidden',''])


def check_activity(data,stats):
    require(set(stats)==set(data))
    for name,entry in stats.items():
        counts=entry['frames_by_active_pairs']
        n=data[name]['decisions']
        require(len(counts)==4 and all(x>=0 for x in counts))
        require(sum(counts)==(n+63)//64)
        require(0<=entry['changes']<sum(counts))
        require(min(entry['helped'],entry['hurt'])>=0)
        require(entry['helped']+entry['hurt']<=n)


if __name__=='__main__':
    check_activity(json.loads((HERE/'local.json').read_text()),
                   json.loads((HERE/'activity.json').read_text()))
    require(certify(json.loads((HERE/'local.json').read_text()))==
            (HERE/'LocalPrices.lean').read_text())
