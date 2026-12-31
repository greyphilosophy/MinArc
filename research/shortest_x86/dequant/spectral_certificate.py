"""Re-evaluate the proposals by direct contraction and certify tickets in Lean."""
from pathlib import Path
import json
import tempfile
from .model import FRONT, LENGTH, normalize, require, spectrum
from .search import capture, clock, elapsed, sha
from .tensor import sign

FREQ = [i for i in range(1,256) if i != 66]


def direct_weights(prefix, lag):
    """Independent signed histogram and matrix product, no butterflies."""
    hist = [[0]*8 for _ in range(256)]
    for i in range(lag,len(prefix)):
        x = prefix[i-lag]
        y = prefix[i]
        for j in range(8):
            hist[x][j] += 1 if y & (1<<j) else -1
    fast = spectrum(prefix,lag)
    result = []
    for freq in FREQ:
        coeff = [0]*8
        for x,row in enumerate(hist):
            s = sign(x,freq)
            for j,z in enumerate(row):
                coeff[j] += s*z
        require(tuple(coeff)==fast[freq], 'spectrum mismatch')
        result.append(sum(x*x for x in coeff))
    return result


def generate(prefix,props):
    text = ['''import Dequant
namespace MinArc.Dequant.SpectralEvidence
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000

-- Index 0 corresponds to frequency 1. Frequency 66 is the mask terminator.
def freq (i : Nat) := if i < 65 then i+1 else i+2
''']
    for lag in range(1,4):
        ws = direct_weights(prefix,lag)
        top,draw = props[2*lag-2:2*lag]
        k = FREQ.index(draw['frequency'])
        j = FREQ.index(top['frequency'])
        require(sum(ws)==draw['norm2']==top['norm2'] and
                max(ws)==ws[j]==top['weight'] and ws[k]==draw['weight'], 'mass')
        require(sum(ws[:k])<=draw['ticket']<sum(ws[:k+1]),'CDF')
        w = f'w{lag}'
        values = ',\n  '.join(','.join(map(str,ws[i:i+8])) for i in range(0,len(ws),8))
        text.append(f'''def {w} : List Nat := [
  {values}]

theorem sample{lag} :
    {w}.length = 254 ∧ {w}.sum = {draw["norm2"]} ∧
    {draw["ticket"]} < {w}.sum ∧
    SQ.select {w} {draw["ticket"]} = some {k} ∧
    {w}[{k}]? = some {draw["weight"]} ∧
    freq {k} * {256**(lag-1)} = {draw["mask"]} := by decide

theorem maximum{lag} :
    {w}[{j}]? = some {top["weight"]} ∧
    freq {j} * {256**(lag-1)} = {top["mask"]} ∧
    {w}.all (fun x => decide (x ≤ {top["weight"]})) = true := by decide
#print axioms sample{lag}
#print axioms maximum{lag}
''')
    return '\n'.join(text)+'end MinArc.Dequant.SpectralEvidence\n'


def confirm(work,control):
    start = clock()
    work = work.resolve()
    data = json.loads((work/'search.json').read_text())
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        inner,_ = capture(d,control.read_bytes())
        prefix = normalize(inner[:FRONT])+inner[FRONT:LENGTH]
        src = generate(prefix,data['proposals'])
        (work/'Samples.lean').write_text(src)
    return dict(prefix=sha(prefix), source=sha(src.encode()), audit=elapsed(start))
