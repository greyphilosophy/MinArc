"""Online information charged in Q24 bits. Public report contains no ordered trace."""
import json
from pathlib import Path
import subprocess
import tempfile

from .architecture import FIXED, INCUMBENT

HERE = Path(__file__).resolve().parent
UNIT = 8 << 24
CODED = 18014432


def threshold(rows, budget):
    """First change count that could tie, plus the supporting slope at that count."""
    base = sum(n*b for n,b,_ in rows)
    need = base - budget
    if need <= 0:
        return dict(changes=0, slope=0, excess=0)
    k = 0
    for gain,n in sorted(((b-low,n) for n,b,low in rows), reverse=True):
        if n*gain >= need:
            k += (need+gain-1)//gain
            excess = sum(m*max(0,b-low-gain) for m,b,low in rows)
            return dict(changes=k,slope=gain,excess=excess)
        k += n
        need -= n*gain
    return dict(changes=k+1,slope=0,excess=sum(n*(b-low) for n,b,low in rows))


def measure(path):
    from ..suffix.screen import signals
    from ..sharing.run import reader_inputs
    signals(path)
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        reader_inputs(w)
        subprocess.run(['g++','-O3','-std=c++17','-I',w,HERE/'acquire.cpp','-o',w/'acquire'],
                       check=True)
        with path.open('rb') as f:
            lines = subprocess.check_output([w/'acquire'],stdin=f).splitlines()
    rows = [tuple(map(int,line.split())) for line in lines]
    if sum(n for n,_,_ in rows) != CODED or any(
            not (n>0 and 0<=low<=b<=2*UNIT) for n,b,low in rows):
        raise ValueError('invalid teacher histogram')
    return dict(coded=CODED,teacher=sum(n*b for n,b,_ in rows),
                comparisons=[dict(target=t,reader=p,**threshold(rows,(t-FIXED-p)*UNIT))
                             for t,p in [(INCUMBENT,0),(INCUMBENT,14415),
                                         (561481,0),(513986,0),(511909,0)]])


def change_limit(units, packed, target):
    # A changed binary forecast can save at most 16 bits. Preserve ties.
    margin = units - (target-FIXED-packed)*UNIT
    return (margin-1)//(2*UNIT) if margin>0 else None


def analyze(snapshot, evidence):
    result = []
    for d in snapshot['full']:
        packed = min(x['packed'] for x in d['rows'])
        limit = change_limit(d['units'],packed,INCUMBENT)
        result.append(dict(name=d['name'],trace=d['trace'],packed_floor_required=packed,
                           teacher_minus_model_q24=evidence['teacher']-d['units'],
                           max_changes_excluded=limit))
    return dict(target=INCUMBENT,reference=evidence,conditional_on_archive=result)


def record():
    return json.loads((HERE/'acquisition.json').read_text())


def certificate(data):
    result = analyze(data,record())
    evidence = result['reference']
    src = ['namespace Capacity.Online']
    for i,row in enumerate(result['conditional_on_archive']):
        k = row['max_changes_excluded']
        if k is None:
            continue
        base = data['full'][i]['units']
        paid = (INCUMBENT-FIXED-row['packed_floor_required'])*UNIT
        src.append(f'theorem archive{i} : {paid} + {k}*268435456 < {base} ∧ '
                   f'{base} ≤ {paid} + {k+1}*268435456 := by decide')
    for i,c in enumerate(evidence['comparisons']):
        k = c['changes']
        slope,excess = c['slope'],c['excess']
        paid = (c['target']-FIXED-c['reader'])*UNIT
        base = evidence['teacher']
        if k:
            src.append(f'theorem teacher{i} : {paid} + {k-1}*{slope} + {excess} < {base} ∧ '
                       f'{base} ≤ {paid} + {k}*{slope} + {excess} := by decide')
        else:
            src.append(f'theorem teacher{i} : {base} ≤ {paid} := by decide')
    return '\n'.join(src+['end Capacity.Online',''])
