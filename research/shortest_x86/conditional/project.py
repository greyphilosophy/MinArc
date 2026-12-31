"""Find the least raw address width that preserves all measured ternary actions."""

import numpy as np, json

a = np.load("pure.npz")
n = a["cnt"].reshape(-1, 2)
seen = n.sum(1) > 0
action = (n[:, 0] > 0).astype(int) + 2 * (n[:, 1] > 0)
# Each pair needing different actions must differ on a retained bit.
# First try disjoint singleton witnesses; only branch on residual conflicts.
x = np.where(seen)[0]
pairs = {}
for i in x:
    j = x[(x < i) & (action[x] != action[i])]
    for k in j:
        pairs.setdefault(int(i ^ k), (int(i), int(k)))
forced = sum(1 << i for i in range(12) if (1 << i) in pairs)
best = 4095


def branch(m):
    global best
    if m.bit_count() >= best.bit_count():
        return
    gap = next((e for e in pairs if e & m == 0), 0)
    if not gap:
        best = m
        return
    while gap:
        b = gap & -gap
        gap -= b
        branch(m | b)


branch(forced)


def pack(k):
    return sum(
        ((k >> i) & 1) << j for j, i in enumerate(i for i in range(12) if best >> i & 1)
    )


labels = {}
for i in x:
    assert labels.setdefault(pack(int(i)), int(action[i])) == action[i]
table = bytes(
    sum((labels.get(i + j, 3) - 1) << (2 * j) for j in range(4))
    for i in range(0, 1 << best.bit_count(), 4)
)
open("actions", "wb").write(table)
out = dict(
    mask=best,
    forced=forced,
    witness=[pairs[1 << i] for i in range(12) if forced >> i & 1],
    observed=len(x),
    pure=int(((action == 1) | (action == 2)).sum()),
    bits=int(n[action != 3].sum()),
    ideal=float(a["price"].ravel()[action != 3].sum()),
    table=len(table),
)
print(out)
open("projection.json", "w").write(json.dumps(out, indent=2))
