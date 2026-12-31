"""Canonicalize separable Walsh features by their complete finite action."""
from itertools import product
from .model import require


def sign(x, mask):
    return 1 - 2 * ((x & mask).bit_count() & 1)


def contraction(x, freq, cut, gauge, swap):
    # Rank-one real tensor train. Changing the basis at the internal
    # bond by -1 requires changing both adjacent cores.
    left = gauge * sign(x, freq & ((1 << cut) - 1))
    right = gauge * sign(x, freq >> cut << cut)
    return right*left if swap else left*right


def canonical(props):
    """Each lag restricts the entire domain of a feature to one byte."""
    result = []
    for p in props:
        f,lag = p['frequency'],p['lag']
        require(0 < f < 256 and 1 <= lag <= 3 and
                p['mask'] == f << (8*(lag-1)), 'tensor input')
        expected = bytes((1-sign(x,f))//2 for x in range(256))
        plans = 0
        for cut,gauge,swap in product(range(1,8), (1,-1), (False,True)):
            truth = bytes((1-contraction(x,f,cut,gauge,swap))//2 for x in range(256))
            require(truth==expected,'tensor mismatch')
            plans += 1
        # Coalesce only when the lag, frequency, and parity reader are
        # identical. A different history hash is a distinct candidate.
        result.append(dict(mask=p['mask'], schedules=plans,
                           zeroes=expected.count(0), ones=expected.count(1)))
    return result
