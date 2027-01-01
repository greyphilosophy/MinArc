# Run with python ranks.py PATH_TO_SIGNALS
import numpy as np, re, sys, hashlib

s = np.memmap(sys.argv[1], dtype="<u2", mode="r").reshape(-1, 8, 16)
data = (
    np.packbits((s[:, :, 0] & 1).astype("u1"), axis=1)
    .ravel()[s[:, 0, 6] >> 8 < 10]
    .tobytes()
)
words = [
    m[0]
    for m in re.finditer(rb"[a-zA-Z\x80-\xff]+", data)
    if m.end() < len(data) and len(m[0]) <= 24
]
last = {}
tree = [0] * (1 + len(words))
out = []


def add(i, d):
    while i < len(tree):
        tree[i] += d
        i += i & -i


for i, w in enumerate(words, 1):
    if w in last:
        j = last[w]
        r = len(last)
        while j:
            r -= tree[j]
            j -= j & -j
        out.append(r)
        add(last[w], -1)
    last[w] = i
    add(i, 1)
assert len(words) == 379205 and len(out) == 356941 and len(last) == 22264
b = np.array(out, dtype="<u2").tobytes()
print(hashlib.sha256(b).hexdigest())
open("ranks.bin", "wb").write(b)
