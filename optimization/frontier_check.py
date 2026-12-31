"""Independent scalar verifier for the V search tree. No priority queue."""
import hashlib
from collections import Counter

from .transforms import LAGS, OPS, MAX_DEPTH, record, decode


def _step(x, op):
    if op < 16:
        lag = LAGS[op % 8]
        pairs = zip(x[lag:], x)
        if op < 8:
            return x[:lag] + bytes((a-b) % 256 for a,b in pairs)
        return x[:lag] + bytes(a^b for a,b in pairs)
    if op == 16:
        return bytes(b ^ 255 for b in x)
    if op == 17:
        return bytes(sum(((b >> j) & 1) << (7-j) for j in range(8)) for b in x)
    if op == 18:
        return bytes(2*b if b < 128 else 511-2*b for b in x)
    if op == 19:
        return bytes(255-b//2 if b % 2 else b//2 for b in x)
    if op == 20:
        return bytes(b ^ (b//2) for b in x)
    return bytes(b ^ (b>>1) ^ (b>>2) ^ (b>>3) ^ (b>>4) ^ (b>>5) ^ (b>>6) ^ (b>>7) for b in x)


def _price(sample, n):
    # Direct minimum over all widths. No grouped skips or early exits.
    by_width = Counter(x.bit_length() for x in sample)
    e = len(sample)
    costs = []
    for k in range(9):
        e -= by_width[k]
        extra = min((n+7)//8 + e, 2 + 3*e) if e else 0
        costs.append((n*k+7)//8 + extra)
    return min(costs)


def _path(label, depth):
    if not isinstance(label,str) or len(label) > 2*depth:
        raise ValueError('bad path length')
    p = bytes.fromhex(label)
    if p.hex() != label or any(op not in OPS for op in p):
        raise ValueError('bad path')
    return p


def verify(data, cert):
    """Rebuild the cut through the tree, plus minima by depth for Lean.

    No omitted child is assumed unprofitable. Recompute its floor using
    the actual page. Aliases can point only to expanded, no-deeper paths.
    """
    if not isinstance(cert, dict) or set(cert) != {
            'version','depth','expanded','aliases','lower','upper','source_sha256','winner'}:
        raise ValueError('bad certificate fields')
    depth = cert['depth']
    if (not 1 <= len(data) <= 4096 or cert['version'] != 1 or
            cert['source_sha256'] != hashlib.sha256(data).hexdigest() or
            type(depth) is not int or not 0 <= depth <= MAX_DEPTH or
            type(cert['lower']) is not int or type(cert['upper']) is not int or
            not isinstance(cert['expanded'], list) or not isinstance(cert['aliases'], dict)):
        raise ValueError('bad certificate or source')
    expanded = {_path(label,depth) for label in cert['expanded']}
    aliases = {_path(a,depth): _path(b,depth) for a,b in cert['aliases'].items()}
    winner = _path(cert['winner'],depth)
    if (len(expanded) != len(cert['expanded']) or b'' not in expanded
            or winner not in expanded or expanded.intersection(aliases)
            or any(p[:-1] not in expanded for p in expanded.union(aliases))):
        raise ValueError('malformed search tree')
    states = {b'':data}
    prices = {}
    groups = {}

    def submit(depth, exact, price):
        key = (depth, exact)
        groups[key] = min(price, groups.get(key, price))

    for p in sorted(expanded,key=len):
        if p:
            states[p] = _step(states[p[:-1]], p[-1])
        prices[p] = 1 + len(p) + _price(states[p], len(data))
        submit(len(p), True, prices[p])

    for p, q in aliases.items():
        if q not in expanded or len(q) > len(p) or _step(states[p[:-1]],p[-1]) != states[q]:
            raise ValueError('invalid state equivalence')

    for p, state in states.items():
        if len(p) == depth:
            continue
        for op in OPS:
            child = p+bytes([op])
            if child in expanded or child in aliases:
                continue
            probe = _step(state[:len(data)//8], op)
            stop = 1 + len(child) + _price(probe,len(data))
            # With room for another instruction its body might cost zero.
            cost = min(stop,2+len(child)) if len(child)<depth else stop
            submit(len(child),False,cost)
    packet = record(states[winner], winner)
    if (cert['lower'] != min(groups.values()) or cert['upper'] != min(prices.values())
            or prices[winner] != cert['upper'] or len(packet) != cert['upper']
            or decode(b'V'+packet, len(data)) != data):
        raise ValueError('incorrect bracket or witness')
    return groups


def verify_spatial(before, after, bits):
    """Independent semantics for commuting byte maps and address gathers.

    Compare every byte and each address basis bit. The latter suffices
    because gathers only permute bits. Never commute across history.
    """
    if bits not in (12, 13, 14, 23):
        raise ValueError('invalid block exponent')

    def signature(program):
        table = bytes(range(256))
        basis = [1 << i for i in range(bits)]
        for op in program:
            if op in '248':
                stride = int(op)
                basis = [(x % stride) * ((1 << bits) // stride) + x // stride
                         for x in basis]
            elif op in 'gGfF':
                for _ in range(2 if op in 'fF' else 1):
                    table = _step(table, 20 if op.islower() else 21)
            else:
                raise ValueError('unsupported spatial operation')
        return table, basis

    if signature(before) != signature(after):
        raise ValueError('invalid spatial equivalence')
