"""Residual-directed synthesis. Fixtures and file names never enter the search."""
import zlib
import numpy as np
from .rediscover_reader import decode


def pick(packets):
    return min(packets, key=len)


def propose(data):
    # Discovery sees only the first half. All lags are causal.
    x = np.frombuffer(data, dtype=np.uint8)
    limit = min(255, len(x)//4)
    if limit < 1:
        return [], []
    indices = np.linspace(limit, len(x)//2-1, min(512, len(x)//2-limit), dtype=int)
    atoms = [(d, c) for d in range(1, limit+1) for c in (-3,-2,-1,1,2,3)]
    lag, coeff = np.array(atoms).T
    values = (x[indices-lag[:, None]] * coeff[:, None]).astype(np.uint8)
    error = x[indices] - values
    # Concentration of residuals, including nonzero offsets.
    def concentration(row):
        counts = np.bincount(row)
        return int(counts @ counts)
    order = sorted(range(len(atoms)), key=lambda i: -concentration(error[i]))
    singles = [(atoms[i],) for i in order[:4]]
    # A losing term can have errors explained by a second losing term.
    # Vote for pairs on sparse observations, then rescore on the entire sample.
    votes = np.zeros((len(atoms), len(atoms)), dtype=np.uint8)
    for k in np.linspace(0, len(indices)-1, min(40, len(indices)), dtype=int):
        votes += error[:, k, None] == values[:, k]
    votes[lag[:, None] >= lag] = 0
    top = np.argpartition(votes.ravel(), -64)[-64:] if votes.size >= 64 else range(votes.size)
    pairs = []
    for f in top:
        i, j = divmod(int(f), len(atoms))
        if votes[i,j]:
            pairs.append((-concentration(error[i]-values[j]), (atoms[i], atoms[j])))
    return singles, [rule for _, rule in sorted(pairs)[:4]]


def transform(data, rule):
    if len(rule) == 1 and rule[0][1] == 0:
        width = rule[0][0]
        return b''.join(data[i::width] for i in range(width))
    x = np.frombuffer(data, dtype=np.uint8)
    residual = x.copy()
    for d, c in rule:
        if not 1 <= d <= 255:
            raise ValueError("invalid lag")
        residual[d:] -= x[:-d] * (c % 256)
    return residual.tobytes()


def encode(data, program):
    header = bytearray([1 + len(program)])
    for rule in program:
        data = transform(data, rule)
        header.append(len(rule))
        header.extend(v % 256 for term in rule for v in term)
    return bytes(header) + zlib.compress(data, 6)


def control(data):
    return pick([b'\0'+data, encode(data, ())])


def search(data, memory=()):
    singles, pairs = propose(data)
    packets = {(): control(data)}
    for rule in singles:
        packets[rule,] = encode(data, (rule,))
    single = len(pick(packets.values()))
    for rule in pairs:
        packets[rule,] = encode(data, (rule,))
    parent = min(packets, key=lambda p: len(packets[p]))
    shallow = len(packets[parent])
    if parent:
        # Reapply the discovery procedure to what the winner failed to explain.
        residual = transform(data, parent[0])
        for group in propose(residual):
            for child in group[:2]:
                program = parent + (child,)
                packets[program] = encode(data, program)
    cold = len(pick(packets.values()))
    # Transfer the lag into a different operation, even if prediction lost.
    if singles:
        source = min(singles, key=lambda rule: len(packets[rule,]))
        width = source[0][0]
        if width > 1:
            layout = ((width, 0),)
            for prefix in ((), (source,)):
                program = prefix + (layout,)
                packets[program] = encode(data, program)
    layout_bytes = len(pick(packets.values()))
    for program in memory:
        if program not in packets:
            packets[program] = encode(data, program)
    winner = pick(packets.values())
    program = next(k for k,v in packets.items() if v == winner)
    return dict(packet=winner, program=program, bytes=len(winner), base=len(packets[()]),
                single=single, shallow=shallow, prediction=cold, cold=layout_bytes,
                ledger=[(k,len(v)) for k,v in packets.items()])
