# Standalone Python decoder for the tested neural rank packet.
import sys, struct, itertools
from array import array

s = open(sys.argv[1], "rb").read()
n, i, *meta = struct.unpack_from("<I4B3I", s)
x = [64, 128, 256][i // 3]
w = [512, 1024, 2048][i % 3]


def bits(seq):
    for u in seq:
        for j in range(7, -1, -1):
            yield u >> j & 1


it = bits(s[20:])
tags = bytearray((1 + next(it) if next(it) else 0) for _ in range(n))
pos = 20 + (2 * n - tags.count(0) + 7) // 8
menu = list(
    itertools.product(
        [4, 8], [64, 128, 256, 512], [1, 4], [0, 65536, 262144, 851968], [8, 64, 256]
    )
)
mask = 2**32 - 1


def decode(data, id, b, N, base):
    if id == 192:
        it = bits(data)
        for _ in range(N):
            v = 0
            for j in range(b):
                v = 2 * v + next(it)
            yield base + v
        return
    grid = 0
    if 193 <= id <= 201:
        grid = id - 192
        id = 82
    p, W, D, R, S = menu[id]
    unit = 4096 << (grid % 5)
    lim = (1 << (p - 1)) - 1
    weights = [[0] * W for _ in range(b)]
    mem = bytearray(R)
    L = prev = 0
    H = mask
    X = int.from_bytes(data[:4], "big")
    idx = 4
    for t in range(N):
        prefix = 1
        for j in reversed(range(b)):
            h = prefix * 2654435761 & mask
            ks = (
                0,
                1 + (prev & 7),
                9 + ((h >> 24) & 15),
                25 + (((h ^ (prev * 2246822519)) & mask) % (W - 25)),
                25 + (h >> 8) % (W - 25),
            )
            z = weights[j]
            k = ((h ^ (prev * 3266489917)) & mask) % R if R else 0
            m = mem[k] if R else 0
            if m >= 128:
                m -= 256
            score = sum(z[u] for u in ks) + m
            delta = 2040 * abs(score) // (abs(score) + S)
            prob = 2048 + (delta if score >= 0 else -delta)
            # The update test below always uses the original 12-bit score.
            den = abs(score) + S
            mag = (
                (2040 * abs(score) << (grid % 5)) + (den // 2 if grid >= 5 else 0)
            ) // den
            q = unit // 2 + (mag if score >= 0 else -mag)
            mid = L + (H - L) * (unit - q) // unit
            y = int(X > mid)
            if y:
                L = mid + 1
            else:
                H = mid
            while L >> 24 == H >> 24:
                X = ((X << 8) & mask) + data[idx]
                idx += 1
                L = (L << 8) & mask
                H = ((H << 8) & mask) + 255
            if t % D == 0 and (prob < 3584 if y else prob > 512):
                d = 2 * y - 1
                for u in ks:
                    z[u] = max(-lim, min(lim, z[u] + d))
                if R:
                    mem[k] = max(-lim, min(lim, m + d)) & 255
            prefix = 2 * prefix + y
        prev = prefix - (1 << b)
        yield base + prev
    assert idx == len(data)


streams = []
for j, (b, base) in enumerate(
    [(x.bit_length() - 1, 0), (w.bit_length() - 1, x), (15, x + w)]
):
    end = pos + meta[j + 3]
    streams.append(decode(s[pos:end], meta[j], b, tags.count(j), base))
    pos = end
assert pos == len(s)
a = array("H", (next(streams[t]) for t in tags))
assert all(next(g, None) is None for g in streams)
if sys.byteorder != "little":
    a.byteswap()
open(sys.argv[2], "wb").write(a.tobytes())
