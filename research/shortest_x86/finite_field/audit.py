"""Check split receipts and emit the finite minimum proofs."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok):
    if not ok:
        raise ValueError('invalid finite-field evidence')


def certify(rows):
    refs = json.loads((HERE.parent/'split/measurements.json').read_text())['files']
    names = ('obj2', 'pic', 'book1')
    cells = {(r['file'], r['mode']): r for r in rows}
    require(len(cells) == len(rows) == 6)
    lines = ['import Field', 'namespace MinArc.BinaryField', '']
    for name in names:
        pair = [cells[name, m] for m in ('control', 'field')]
        ref = refs[name]
        require(pair[0]['sha256'] == ref['sha'] and pair[0]['total'] == ref['elf'])
        for r in pair:
            require(r['header'] == ref['header'] and r['stream'] > 4 and r['reader'] > 0)
            require(r['reader'] + r['header'] + r['stream'] == r['total'])
            require(r['decode_seconds'] > 0 and len(bytes.fromhex(r['sha256'])) == 32)
        a, b = sorted(pair, key=lambda r: r['total'])
        print(name, a['mode'], a['total'], 'margin', b['total']-a['total'])
        for r in (a,b):
            lines.append(f"def {name}_{r['mode']} : Cost := ⟨{r['reader']}, {r['header']}, {r['stream']}⟩")
        x, y = [name+'_'+r['mode'] for r in (a,b)]
        lines.extend([f'theorem {name}_minimum : ∀ c ∈ [{x}, {y}], {a["total"]} ≤ total c :=',
                      f'  minimum {x} {y} (by decide)', ''])
    return '\n'.join(lines+['end MinArc.BinaryField',''])


if __name__ == '__main__':
    require(certify(json.loads((HERE/'results.json').read_text())) ==
            (HERE/'Prices.lean').read_text())
