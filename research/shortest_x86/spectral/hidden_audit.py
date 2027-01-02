"""Receipt checks and Lean witnesses for hidden and combined architecture menus."""
import json
import math
from .audit import HERE, require, certify as fixed_certify


def finalists(rows):
    first=min(rows[1:],key=lambda r:r['total'])
    compact=min(rows[1:],key=lambda r:(r['total'],r['stream']))
    return [rows[0],first]+([compact] if compact!=first else [])


def price(r):
    return '⟨%d, %d, %d, %d⟩' % tuple(r[k] for k in ('reader','header','selector','stream'))


def certify(data):
    fixed=json.loads((HERE/'results.json').read_text())
    require(fixed_certify(fixed)==(HERE/'SpectralPrices.lean').read_text())
    refs=json.loads((HERE.parent/'split/measurements.json').read_text())['files']
    require(set(data)==set(fixed))
    lines=['import Hidden','import SpectralPrices','namespace MinArc.Spectral.Hidden','']
    for name in sorted(data):
        fit=data[name]
        bins=fit['bins']
        require(len(set(bins))==len(bins)==3 and all(type(k)==int and 1<=k<2048 for k in bins))
        power=fit['power']
        require(len(power)==4 and all(math.isfinite(p) and p>=0 for p in power))
        require(power==sorted(power,reverse=True))
        reference=json.loads((HERE/'spectrum.json').read_text())[name]
        require(fit['decisions']==reference['bits']+reference['omitted_bits'])
        rows=fit['rows']
        require([r['mask'] for r in rows]==list(range(8)))
        require(rows[0]['sha']==refs[name]['sha'] and rows[0]['total']==refs[name]['elf'])
        require(rows[0]['stream']==refs[name]['main'])
        for r in rows:
            require(r['header']==refs[name]['header'])
            require(r['selector']==(1+2*r['mask'].bit_count() if r['mask'] else 0))
            require(r['stream']>4 and r['reader']>0 and len(bytes.fromhex(r['sha']))==32)
            require(sum(r[k] for k in ('reader','header','selector','stream'))==r['total'])
        for r in finalists(rows):
            require(r['output']==refs[name]['output'] and r['seconds']>0)
        for r in rows:
            if 'output' in r:
                require(r['output']==refs[name]['output'] and r['seconds']>0)
        lines.append(f'def {name}Layers : List Price := [')
        lines.append(',\n'.join('  '+price(r) for r in rows[1:])+']')
        for tag,menu,group in [('layers',name+'Layers',rows[1:]),
                ('combined',f'({name} ++ {name}Layers)',fixed[name]+rows[1:])]:
            win=min(group,key=lambda r:r['total'])
            key=f'{name}_{tag}'
            lines.append(f'def {key} : Price := {price(win)}')
            lines.append(f"theorem {key}_min : {key} ∈ {menu} ∧ total {key} = {win['total']} ∧")
            lines.append(f'    (∀ x ∈ {menu}, total {key} ≤ total x) := by')
            lines.append(f'  exact ⟨by decide, rfl, (minimum {key} {menu} (by decide)).2⟩')
        lines.append('')
        print(name,bins,'hidden',min(r['total'] for r in rows[1:]),'combined',win['total'])
    return '\n'.join(lines+['end MinArc.Spectral.Hidden',''])


if __name__=='__main__':
    require(certify(json.loads((HERE/'hidden.json').read_text()))==
            (HERE/'HiddenPrices.lean').read_text())
