"""Learning latency and conservative finite-horizon screens for capacity."""
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PREFIX = 16384


def probe(path):
    from .models import PLANS, render
    from ..suffix.screen import signals
    signals(path)
    rows = {}
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        for name in PLANS:
            src,trie = render(name)
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,HERE/'velocity.cpp',
                            '-o',w/'measure'],check=True)
            with path.open('rb') as f:
                first,n,peak,total = map(int,subprocess.check_output([w/'measure'],stdin=f).split())
            rows[name] = dict(first=first,changed=n,peak=peak,total=total)
    return rows


if __name__ == '__main__':
    import sys
    print(json.dumps(probe(Path(sys.argv[1])),indent=2))


def charge(q):
    """Exact integer port of quant/envelope.cpp cost(2*q+1)."""
    d = 16384*(2*q+1)+1
    v = 30-(d.bit_length()-1)
    if d << v > 1 << 30:
        v -= 1
    m = (1 << 90)//(d << v)
    for _ in range(24):
        m = m*m >> 60
        v *= 2
        if m >= 2 << 60:
            m //= 2
            v += 1
    return v


def gains():
    # Complementing for y=0 preserves distance. Monotonicity makes each
    # exact-width window sufficient for all smaller changes at that width.
    costs = [charge(q) for q in range(32768)]
    if any(a < b for a,b in zip(costs,costs[1:])):
        raise ValueError('nonmonotone charge')
    return {d:max(a-b for a,b in zip(costs,costs[d:])) for d in (1,16,256,32767)}


def ramp(ceilings, rate, steps):
    """A single persistent correction starts at zero, then moves by <= rate."""
    if type(rate) is not int or type(steps) is not int or min(rate,steps)<0:
        raise ValueError('invalid learning schedule')
    return [next(g for d,g in sorted(ceilings.items()) if d>=min(32767,t*rate))
            if t*rate else 0 for t in range(steps+1)]


def report(data):
    from .architecture import INCUMBENT, FIXED
    from .acquisition import UNIT
    from .models import PLANS
    samples = json.loads((HERE/'velocity.json').read_text())
    ceilings = gains()
    rows = []
    ramps = {str(r):sum(ramp(ceilings,r,64)) for r in (1,4,16,512)}
    for plan in data['full']:
        name = plan['name']
        width,words,growth = PLANS[name]
        packed = min(r['packed'] for r in plan['rows'])
        margin = plan['units'] - (INCUMBENT-FIXED-packed)*UNIT
        # A causal patch starts learning at the first of the final 65
        # decisions. Its initial output is unchanged. At most 64 remain.
        limits = {str(d):(margin-1)//gain if margin>0 else None
                  for d,gain in ceilings.items()}
        rows.append(dict(name=name,initial_readout=32 if growth else 48 if name=='routed' else width,
                         lexical=words,earliest_growth_after=65536 if growth else None,
                         mixer_period=1,recurrent_period=8,prefix=samples[name],
                         packed_floor_required=packed,max_late_changes_excluded=limits,
                         excluded_ramp_rates=[r for r,cost in ramps.items() if margin>cost]))
    return dict(prefix_decisions=PREFIX,ramp_64_q24=ramps,charge_ceiling_q24=ceilings,plans=rows,
                excluded_last_64={str(d):[r['name'] for r in rows
                    if (r['max_late_changes_excluded'][str(d)] or 0)>=64] for d in ceilings})


def certificate(data):
    from .architecture import INCUMBENT, FIXED
    from .acquisition import UNIT
    info = report(data)
    out = ['namespace Capacity.Velocity']
    for rate,cost in info['ramp_64_q24'].items():
        xs = ramp(info['charge_ceiling_q24'],int(rate),64)
        out.append(f'theorem ramp{rate} : ({xs} : List Nat).sum = {cost} := by decide')
    for i,(plan,row) in enumerate(zip(data['full'],info['plans'],strict=True)):
        paid = (INCUMBENT-FIXED-row['packed_floor_required'])*UNIT
        base = plan['units']
        for rate in row['excluded_ramp_rates']:
            gain = info['ramp_64_q24'][rate]
            out.append(f'theorem drift{i}_{rate} : {paid} + {gain} < {base} := by decide')
        for d,gain in info['charge_ceiling_q24'].items():
            k = row['max_late_changes_excluded'][str(d)]
            if k is not None:
                out.append(f'theorem limit{i}_{d} : {paid} + {k}*{gain} < {base} ∧ '
                           f'{base} ≤ {paid} + {k+1}*{gain} := by decide')
    return '\n'.join(out+['end Capacity.Velocity',''])
