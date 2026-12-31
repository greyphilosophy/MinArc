"""Bound direct AL-only regeneration of the raw inner prefix before assembly."""
from . import search as s
from .. import alu_search as alu, orbit_bounds


def discover(inner, incumbent):
    s.check(s.digest(inner) == s.INNER and inner.endswith(bytes(4)))
    prefix = inner[:-s.TAIL]
    event = orbit_bounds.collision(prefix)
    if not event:
        return '', dict(status='open', reason='no inconsistent successors')
    # Grant the same four free trailing zeroes as the existing loader,
    # plus free transfer of control, initialization, headers and storage.
    tail = s.TAIL-4
    n = len(prefix)
    lower = tail+event['lower']
    i,j = event['indices']
    x,y,z = event['values']
    report = dict(status='excluded' if lower >= incumbent else 'open',
                  evidence=event, charged_tail=tail, lower=lower,
                  prefix_bytes=n, priced_members=0, inner=s.INNER)
    source = alu.source('', embedded=True)
    source += f'''
namespace WideALU
theorem prefixBound (xs code : List UInt8) (fuel extra : Nat)
    (bounded : fuel < TinyProof.modulus) (len : xs.length = {n})
    (p : xs[{i}]? = some {x}) (q : xs[{i+1}]? = some {y})
    (s : xs[{j}]? = some {x}) (t : xs[{j+1}]? = some {z})
    (run : Produces fuel code xs) :
    {lower} ≤ {tail} + code.length + extra := by
  have h := collisionFloor xs code fuel {i} {j} {x} {y} {z}
    (by rw [len]; decide) bounded p q s t (by decide) run
  omega
end WideALU
'''
    if lower >= incumbent:
        source += f'theorem prefixCut : {incumbent} ≤ {lower} := by decide\n'
    return source, report


def stateful(inner, incumbent, *, shared=False):
    """Bound two-register programs without assuming an AL-only transition."""
    from .. import state_search as state
    s.check(s.digest(inner) == s.INNER and inner.endswith(bytes(4)))
    prefix = inner[:-s.TAIL]
    hit = state.obstruction(prefix)
    if not hit:
        return '', dict(status='open', reason='insufficient distinct continuations')
    n, tail = len(prefix), s.TAIL-4
    lower = n+3+tail
    facts, args = state.window_evidence(prefix, hit, 'statePrefix')
    proof = facts + f'''
set_option maxRecDepth 8192 in
theorem statePrefixBound (xs code : List UInt8) (fuel extra : Nat)
    (len : xs.length = {n}) {args} (run : Produces fuel code xs) :
    {lower} ≤ {tail} + code.length + extra := by
  have h := exclude xs code fuel run {hit['byte']} {hit['width']} _
    statePrefixDistinct seen (by decide)
  omega
'''
    if lower >= incumbent:
        proof += f'theorem statePrefixCut : {incumbent} ≤ {lower} := by decide\n'
    report = dict(status='excluded' if lower >= incumbent else 'open',
                  evidence=hit, charged_tail=tail, lower=lower, prefix_bytes=n,
                  priced_members=0, inner=s.INNER)
    return state.source(proof, embedded=True, shared=shared), report
