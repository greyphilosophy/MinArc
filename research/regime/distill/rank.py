"""Rank binary changes to the learning rate by soft and hard gradients."""

from collections import defaultdict
import json, math

data = defaultdict(dict)
for row in open("scores"):
    j, k, n, t, h, t2, h2 = map(float, row.split())
    data[int(j)][int(k)] = (n, t, h, t2, h2)


def rank(j):
    a = data[j]
    for k in sorted(a):
        for equal in (False, True):
            if j >= 18 and not equal:
                continue
            if k == max(a) and not equal:
                continue
            for invert in (False, True):
                if j >= 18 and invert:
                    continue
                if equal and len(a) == 2:
                    continue
                ids = [i for i in a if ((i == k) if equal else (i <= k)) != invert]
                if not ids:
                    continue
                n, t, h, t2, h2 = map(sum, zip(*(a[i] for i in ids)))
                if t * h <= 0 or n < 10000:
                    continue
                # Both student objectives must agree on the local direction.
                d = -1 if t > 0 else 1
                score = math.sqrt(abs(t * h))
                yield dict(
                    j=j,
                    k=k,
                    equal=int(equal),
                    invert=int(invert),
                    d=d,
                    score=score,
                    soft=t,
                    hard=h,
                    n=n,
                )


rows = []
for j in data:
    best = max(rank(j), key=lambda r: r["score"], default=None)
    if best:
        rows.append(best)
rows.sort(key=lambda r: -r["score"])
json.dump(rows, open("rank.json", "w"), indent=2)
for r in rows:
    print(
        *(r[k] for k in ("j", "k", "equal", "invert", "d")),
        round(r["soft"], 2),
        round(r["hard"], 2)
    )
