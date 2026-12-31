"""Audit recursive Calgary recipe mass. Hide cut receipts to reopen obligations."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from . import search as s
from ..suffix.audit import verify_native


def prior(depth):
    """Exact prefix mass grouped by (key, expanded), without syntax enumeration."""
    if not 0 <= depth <= 8:
        raise ValueError('depth outside 0..8')
    d, states = 1, Counter()
    for _ in range(depth+1):
        out = Counter({(0, False): 8*d*d})
        for (k, long), a in states.items():
            out[k, True] += 8*a*d
            for bit in range(7):
                out[k ^ (1 << bit), long] += a*d
            for (j, other), b in states.items():
                out[k ^ j, long or other] += 8*a*b
        total = sum(states.values())
        s.check(sum(out.values()) == 8*d*d + 15*total*d + 8*total*total)
        d, states = 32*d*d, out
        s.check(sum(states.values()) <= d)
    return d, states


def ledger(data, settings, cuts):
    bounds, sha = s.validate(data, settings)
    capped = [row['key'] for row in data['rows'] if row['cut']]
    if cuts is None:
        cuts = len(capped)
    if not 0 <= cuts <= len(capped):
        raise ValueError('invalid number of retained cuts')
    for k in capped[cuts:]:
        bounds[k] = 0
    return bounds, sha


def proof(bounds, winner, size):
    s.check(len(bounds) == 128 and all(type(b) is int and b >= 0 for b in bounds))
    s.check(type(winner) is int and 0 <= winner < 128 and type(size) is int)
    n = size - s.FIXED
    s.check(bounds[winner] == n and n > 0)
    pending = [k for k, b in enumerate(bounds) if b < n]
    units = 128 + 255*len(pending)
    source = s.proof_text() + (s.HERE/'Mass.lean').read_text().removeprefix('import Bounds')
    source += f'''
namespace Recursive
set_option maxRecDepth 8192
set_option maxHeartbeats 10000000
def observed : Vector Nat 128 := #v{bounds}
def lower (k : Key) := observed[k]
theorem counted : budget {n} lower root = {units} := by decide
theorem frontier : refineAt lower {n} root = {pending} := by decide
theorem possible (prices : Key → Nat) (sound : ∀ k, lower k ≤ prices k)
    (p : Recipe) (win : charge prices p < {size}) :
    normalize p ∈ ({pending} : List Key) := by
  rw [← frontier]
  exact outstanding prices lower {n} sound p win
'''
    if pending:
        source += f"""
theorem discharge (prices : Key → Nat) (sound : ∀ k, lower k ≤ prices k)
    (remaining : ∀ k ∈ ({pending} : List Key), {n} ≤ prices k) :
    ∀ p, {size} ≤ charge prices p := by
  intro p
  apply Nat.le_of_not_gt
  intro win
  have h := remaining _ (possible prices sound p win)
  exact (Nat.not_le_of_gt win) (familyClosed prices {n} _ h p rfl)
"""
    if units < 256:
        source += f'''
theorem minimum (prices : Key → Nat) (sound : ∀ k, lower k ≤ prices k)
    (hit : prices {winner} = {n}) :
    ∀ p, charge prices (canonical {winner}) ≤ charge prices p :=
  massMinimum prices lower {winner} {n} sound hit (by rw [counted]; decide)
'''
    return source+'end Recursive\n', pending, units


def audit(data, native, depth, cuts, save=None, inner=None, state_inner=None):
    bounds, sha = ledger(data, s.menu(), cuts)
    verify_native(dict(sha=sha), native)
    code, pending, units = proof(bounds, data['winner'], data['total'])
    families = {}
    shared = False
    if inner is not None:
        from .alternative import discover
        extra, families['direct_alu_prefix'] = discover(inner.read_bytes(), data['total'])
        code += extra
        shared = bool(extra)
    if state_inner is not None:
        from .alternative import stateful
        extra, families['stateful_prefix'] = stateful(state_inner.read_bytes(), data['total'],
                                                       shared=shared)
        code += extra
    try:
        s.lean(code)
    except subprocess.CalledProcessError as exc:
        raise ValueError(exc.output) from exc
    if save:
        with save.open('x') as dest:
            dest.write((s.HERE/'Recursive.lean').read_text()+'\nopen Recursive\n'+code)
    d, states = prior(depth)
    weights = [states[k, False]+states[k, True] for k in range(128)]
    order = sorted(pending, key=lambda k: (-weights[k], k))
    # Exact symbolic sum of upper terms relative to the incumbent, one
    # per unpriced compact key. Never expand a giant positive exponent.
    residual = Counter(8*(data['total']-s.FIXED-bounds[r['key']])
                       for r in data['rows'] if r['cut'])
    histogram = Counter(b+s.FIXED-data['total'] for b in bounds)
    unresolved = pending or any(f['status'] == 'open' for f in families.values())
    return dict(scope='Recursive.charge with archived Calgary evidence and listed alternatives',
                alternatives=families,
                incumbent=data['total'], winner=data['winner'], target=native['output'],
                status='open' if unresolved else 'minimum conditional on native receipts',
                residual_upper_pow2=dict(sorted(residual.items())), bucket_units=units, threshold=256, floor_deltas=dict(sorted(histogram.items())),
                syntax=dict(depth=depth, denominator=d, assigned=sum(weights),
                            unassigned=d-sum(weights), pending=sum(weights[k] for k in pending),
                            mass_by_key=weights),
                obligations=[dict(key=k, speed=next(r['speed'] for r in data['rows'] if r['key']==k),
                                  mask=k//16, required_packed_floor=data['total']-s.FIXED)
                             for k in order])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--depth', type=int, default=4)
    parser.add_argument('--cuts', type=int)
    parser.add_argument('--lean-out', type=Path)
    parser.add_argument('--alu-prefix', type=Path, help='include direct regeneration of the pinned inner ELF prefix')
    parser.add_argument('--state-prefix', type=Path, help='bound direct stateful regeneration of the pinned prefix')
    args = parser.parse_args(argv)
    read = lambda name: json.loads((s.HERE/name).read_text())
    print(json.dumps(audit(read('results.json'), read('native.json'), args.depth,
                           args.cuts, args.lean_out, args.alu_prefix, args.state_prefix), indent=2))
