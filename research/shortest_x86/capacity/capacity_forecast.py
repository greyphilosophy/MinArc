"""Retrospective capacity validation and encoder-only book1 observations."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from . import sparse as sp

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE/(name+'-book1.json')).read_text())


def forecast(x,y):
    # Forecast K=48,64 from 16,32 only. Preserve exact sixths of a byte.
    return [8*y-2*x,9*y-3*x]


def retrospective():
    s,n = load('sparse'),load('nonlinear')
    if s['input_sha256']!=n['input_sha256'] or [r['plan'] for r in s['rows']]!=sp.grid():
        raise ValueError('incompatible reports')
    cells = [[r['plan'][1],r['plan'][3],min(r['sizes'])] for r in s['rows']]
    cells += [[32,r['plan'][1],min(r['sizes'])] for r in n['rows'] if r['plan'][1]!=30]
    prices = [c[2] for c in cells[:16]]
    cuts = [prices[i:i+4] for i in range(0,16,4)]
    series = [[min(group) for group in cuts],*zip(*cuts)]
    tests = []
    for policy,(x,y,u,v) in zip(('best','1','2','4','8'),series):
        prediction = forecast(x,y)
        errors = [abs(a-6*b) for a,b in zip(prediction,[u,v])]
        baseline = [6*abs(y-b) for b in [u,v]]
        tests.append(dict(banks=policy,train=[x,y],actual=[u,v],forecast6=prediction,
                          absolute_error6=errors,carry_error6=baseline))
    return dict(cells=cells,minimum=min(cells,key=lambda c:c[2]),tests=tests)


def proof(report):
    r = report['retrospective']
    if r != retrospective():
        raise ValueError('measurements changed')
    def literal(c):
        return '⟨%d,%d,%d⟩'%tuple(c)
    text = (HERE/'CapacityForecast.lean').read_text()+'\nopen MinArc.CapacityForecast\n'
    text += 'def cells : List Cell := ['+','.join(map(literal,r['cells']))+']\n'
    text += f"""theorem minimum : {literal(r['minimum'])} ∈ cells ∧
    ∀ c ∈ cells, {r['minimum'][2]} ≤ c.bytes := by decide
"""
    for i,t in enumerate(r['tests']):
        x,y=t['train']
        u,v=t['actual']
        a,b=t['forecast6']
        e,f=t['absolute_error6']
        text += f"""theorem backtest{i} : predict6 {x} {y} = ({a},{b}) ∧
    Int.natAbs ({a}-6*{u}) = {e} ∧ Int.natAbs ({b}-6*{v}) = {f} := by decide
"""
    return text


def trace(data):
    s = load('sparse')
    row = s['rows'][s['selected']]
    if row['plan'] != [72,64,2,30] or sp.ph.dual.sfx.sha(data)!=s['input_sha256']:
        raise ValueError('expected sparse book1 winner')
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'observe'
        subprocess.run(['g++','-std=c++17','-ffp-contract=off','-march=x86-64',
            '-fno-math-errno','-O3','-DENCODE','-DCAPACITY_TRACE','-DSAT_BLOCK=0',
            '-DTRANSFER=0','-DAUX_END=0','-DDIFFER=12','-DRATE64=1','-DMODE=1',
            '-DPARALLEL=64','-DEXPERT_WIDTH=30',f'-DLENGTH={len(data)}','-DBANKS=2',
            '-DINITIAL=64','-DSTEER=3.75','-DPHASE_ERRORS=32768','-DGUIDE=8',
            '-DSTOP=1',HERE/'dual.cpp','-o',exe],check=True)
        run = subprocess.run([exe],input=data,capture_output=True,check=True)
    return summarize(run.stdout,run.stderr,row)


def summarize(packet,log,row):
    if len(packet)!=row['stream']:
        raise ValueError('instrumentation changed stream length')
    items = log.splitlines()[-1].split()
    steps,zeros,ones,same,reuses,better,worse,flips = map(int,items[:8])
    d,a,before,after,shared,full = map(float,items[8:])
    if steps!=8*768771 or zeros+ones!=steps or not 0<d or not 0<a:
        raise ValueError('invalid moments')
    return dict(steps=steps,zeros=zeros,ones=ones,unanimous=same,reuses=reuses,
                better=better,worse=worse,steering_reversals=flips,
                diagonal=d,aggregate=a,pooled_correlation=(a/d-1)/63,
                effective_lanes=64*d/a,before_bits=before,after_bits=after,
                shared_bits=shared,full_bits=full,packet_sha256=sp.ph.dual.sfx.sha(packet))


def check(report):
    if report['observations']['packet_sha256'] != load('forecast')['observations']['packet_sha256']:
        raise ValueError('packet differs from recorded replay')
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp)/'Forecast.lean'
        file.write_text(proof(report))
        subprocess.run(['lean',file],check=True,stdout=subprocess.PIPE)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('book1',type=Path,nargs='?')
    args = parser.parse_args()
    report = load('forecast')
    if args.book1:
        report = dict(retrospective=retrospective(),observations=trace(args.book1.read_bytes()))
    check(report)
    print(json.dumps(report,indent=2))
