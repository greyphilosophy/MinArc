"""Validate the complete mask grid, control digests and native replay receipts."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent


def require(condition):
    if not condition:
        raise ValueError('inconsistent spectral receipt')


def certify(data):
    refs=json.loads((HERE.parent/'split/measurements.json').read_text())['files']
    require(set(data)=={'obj2','book1','pic'})
    lines=['import Spectral','namespace MinArc.Spectral','']
    for name in sorted(data):
        rows=data[name]
        ref=refs[name]
        require([r['mask'] for r in rows]==list(range(8)))
        require(rows[0]['sha']==ref['sha'] and rows[0]['total']==ref['elf'])
        require(rows[0]['stream']==ref['main'])
        finalist=min(rows[1:],key=lambda r:r['total'])
        for r in rows:
            require(r['selector']==int(r['mask']!=0) and r['header']==ref['header'])
            require(r['stream']>4 and r['reader']>0 and len(bytes.fromhex(r['sha']))==32)
            require(sum(r[k] for k in ('reader','header','selector','stream'))==r['total'])
            if r in (rows[0],finalist):
                require(r['output']==ref['output'] and r['seconds']>0)
        best=min(rows,key=lambda r:r['total'])
        print(name,'winner',best['mask'],best['total'],'best spectral',finalist['mask'],finalist['total'])
        lines.append(f'def {name} : List Price := [')
        lines.append(',\n'.join('  ⟨%d, %d, %d, %d⟩' % tuple(r[k] for k in
                     ('reader','header','selector','stream')) for r in rows)+']')
        for suffix,winner,menu in [('all',best,name),('spectral',finalist,f'{name}.tail')]:
            p=f"{name}_{suffix}"
            lines.append(f"def {p} : Price := ⟨{winner['reader']}, {winner['header']}, {winner['selector']}, {winner['stream']}⟩")
            lines.append(f"theorem {p}_min : {p} ∈ {menu} ∧ total {p} = {winner['total']} ∧")
            lines.append(f"    (∀ x ∈ {menu}, total {p} ≤ total x) := by")
            lines.append(f"  exact ⟨by decide, rfl, (minimum {p} {menu} (by decide)).2⟩")
        lines.append('')
    return '\n'.join(lines+['end MinArc.Spectral',''])


if __name__=='__main__':
    require(certify(json.loads((HERE/'results.json').read_text()))==
            (HERE/'SpectralPrices.lean').read_text())
