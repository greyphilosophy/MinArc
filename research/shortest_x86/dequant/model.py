"""Build-only, integer sample-and-query access. No floating-point sampling."""
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from itertools import accumulate, product
from random import Random

FRONT = 24744
LENGTH = FRONT + 4800
N = 192
WIDTH = 25
# Rows of the seismic header matrix. A nonzero pivot gates an observed row.
PIVOTS = (None, (56, 1), (57, 11))
RATES = ('1e-10', '9e-11', '1.1e-10')
SEED = 20261230


def require(ok, label):
    if not ok:
        raise ValueError(label)


def normalize(front, undo=False):
    x = bytearray(front)
    i = 0
    while i + 4 < len(x):
        if (x[i] & 254) == 232:
            val = x[i+1:i+5]
            if undo:
                t = int.from_bytes(val, 'big')
                if 256 <= t < 65536:
                    x[i+1:i+5] = (t-i-5).to_bytes(4, 'little', signed=True)
                    i += 4
            else:
                t = i+5+int.from_bytes(val, 'little', signed=True)
                if 256 <= t < min(65536, len(x)):
                    x[i+1:i+5] = t.to_bytes(4, 'big')
                    i += 4
        i += 1
    return bytes(x)


def rank_one(header, pivot, undo=False):
    """A = u v^T + R (mod 256). Pivot column is transmitted, hence causal."""
    require(len(header) == N*WIDTH, 'header size')
    if pivot is None:
        return header
    a, k = pivot
    require(0 <= a < N-1 and 0 <= k < WIDTH, 'pivot')
    v = list(header[a*WIDTH:(a+1)*WIDTH])
    tag, v[k] = v[k], 0
    out = bytearray(header)
    for i in range(a+1, N):
        if header[i*WIDTH+k] == tag:
            for j, b in enumerate(v):
                h = i*WIDTH+j
                out[h] = (header[h] + (b if undo else -b)) % 256
    return bytes(out)


def fwht(a):
    """Unnormalized Walsh-Hadamard transform, natural bit order."""
    b = list(a)
    w = 1
    while w < len(b):
        for i in range(0, len(b), 2*w):
            for j in range(i, i+w):
                x, y = b[j], b[j+w]
                b[j], b[j+w] = x+y, x-y
        w *= 2
    return b


@dataclass
class SQ:
    rows: list

    def __post_init__(self):
        self.cdf = list(accumulate(sum(x*x for x in r) for r in self.rows))
        self.norm2 = self.cdf[-1] if self.cdf else 0

    def query(self, i, j):
        return self.rows[i][j]

    def sample(self, ticket):
        if not self.norm2:
            return None
        require(0 <= ticket < self.norm2, 'ticket')
        return bisect_right(self.cdf, ticket)


def spectrum(prefix, lag):
    # C[x,j] = signed count of target bit j following a history byte x.
    columns = [[0]*256 for _ in range(8)]
    for x, y in zip(prefix, prefix[lag:]):
        for j, col in enumerate(columns):
            col[x] += 1 if y & (1 << j) else -1
    return list(zip(*(fwht(c) for c in columns)))


def propose(prefix):
    rng = Random(SEED)
    rows = []
    for lag in (1, 2, 3):
        coeff = spectrum(prefix, lag)
        # 0x42 is the loader terminator. DC is already a separate control.
        legal = [f for f in range(1,256) if f != 66]
        access = SQ([coeff[f] for f in legal])
        peak = max(range(len(legal)), key=lambda i: sum(
            access.query(i,j)**2 for j in range(8)))
        ticket = rng.randrange(access.norm2) if access.norm2 else None
        draw = access.sample(ticket)
        for kind, i in [('peak',peak), ('sample',draw)]:
            f = legal[i] if i is not None else 0
            rows.append(dict(lag=lag, kind=kind, frequency=f, norm2=access.norm2,
                             ticket=ticket if kind=='sample' else None,
                             weight=sum(v*v for v in coeff[f]),
                             mask=f << (8*(lag-1))))
    return rows


def encode_masks(masks):
    parts = [m.to_bytes((m.bit_length()+7)//8,'big') for m in masks]
    require(len(parts)==32 and all(len(x)<=8 and b'B' not in x for x in parts),'mask')
    return b'B'.join(parts)+b'B'


def parse_masks(digits):
    result = [int.from_bytes(b,'big') for b in digits.split(b'B')[:-1]]
    require(encode_masks(result)==digits, 'bad mask table')
    return result
