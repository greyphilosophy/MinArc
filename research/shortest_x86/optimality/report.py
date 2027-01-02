"""Generate the comparison and its closed Lean statements from one ledger."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTROL = dict(obj2=123736, book1=262216, geo=123184, news=165984, pic=99168,
               book2=195696, obj1=88280, progl=90944, paper1=93304, bib=101056,
               trans=92232, progc=89992, progp=87672, paper2=100248, all=569084)
KEYS = 'base context residual calibration learning representation'.split()


def diagnostic(raw):
    # LSB of next byte against LSB of preceding byte.
    counts = [0]*4
    for x,y in zip(raw, raw[1:]):
        counts[2*(x&1)+(y&1)] += 1
    return counts


ORDER = 'book1 book2 paper1 paper2 news bib trans progc progl progp obj1 obj2 neural'.split()


def render(rows):
    lines = ['| Input | Control | Base | Context | Residual | Prior | Fast | Delta | Best | Saved |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    lean = ['import Init', '', 'namespace CalgaryOptimality', '']
    for name, row in rows.items():
        prices = {k:row[k][0] for k in KEYS}
        prices['control'] = CONTROL[name]
        if name == 'all':
            prices['shared'] = row['shared']
        best = min(prices, key=prices.get)
        low = prices[best]
        saved = CONTROL[name]-low
        cols = [name, CONTROL[name], *[prices[k] for k in KEYS], best, saved]
        lines.append('| ' + ' | '.join(map(str,cols)) + ' |')
        lean += [f'theorem {name}_minimum :',
                 f'    {low} ∈ ({list(prices.values())} : List Nat) ∧',
                 f'    (∀ n ∈ ({list(prices.values())} : List Nat), {low} ≤ n) ∧',
                 f'    {low} + {saved} = {CONTROL[name]} := by decide', '']
        a,b,c,d = row['table']
        # Two distinct conditional modes in probability space, even if both
        # have the same most likely bit. Test both bins for imbalance.
        lean += [f'theorem {name}_signal :',
                 f'    {a}*{d} ≠ {b}*{c} ∧ ({a} ≠ {b} ∨ {c} ≠ {d}) := by decide','']
    parts = [min(CONTROL[n], *(r[k][0] for k in KEYS)) for n,r in rows.items() if n!='all']
    joint = rows['all']['shared']
    lean += ['theorem grouping :', f'    {joint} < ({parts} : List Nat).sum := by decide',
             '', 'end CalgaryOptimality']
    lines.extend(['', '| Trace | Bits | Residual × 65536 | After miss | After hit | Ideal bytes | − step | + step |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    trace = (HERE/'trace.txt').read_text().splitlines()
    totals = [0]*4
    proofs = []
    for name, line in zip(ORDER, trace, strict=True):
        cells = line.split()
        count, residual, miss, hit = map(int, cells[:4])
        if name == 'neural':
            if totals != [count,residual,miss,hit] or count != 18014432:
                raise ValueError('trace totals')
        else:
            totals = [x+int(y) for x,y in zip(totals,cells)]
        proofs += [f'theorem {name}_gradient :',
                   f'    ({miss} : Int) + ({hit}) = ({residual}) ∧ ({residual} : Int) ≠ 0 := by decide','']
        lines.append('| ' + ' | '.join([name]+cells) + ' |')
    lean[-1:-1] = proofs
    return {'Results.lean' :'\n'.join(lean)+'\n', 'results.md':'\n'.join(lines)+'\n'}


def audit():
    rows = json.loads((HERE/'ledger.json').read_text())
    if set(rows) != set(CONTROL):
        raise ValueError('missing file')
    for name, text in render(rows).items():
        if (HERE/name).read_text() != text:
            raise ValueError(name)
    print((HERE/'results.md').read_text())


if __name__ == '__main__':
    audit()
