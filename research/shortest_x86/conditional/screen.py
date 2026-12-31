import numpy as np

h = np.fromfile("hist", "i4").reshape(17, -1, 2)
for i, v in enumerate(h):
    a, b = v.T
    if not a.sum():
        continue
    p = (np.arange(len(a)) + 0.5) / 32768
    n = a + b
    u = np.maximum(n, 1)

    def score(q):
        return (a * np.log2((1 - q) / (1 - p)) + b * np.log2(q / p)) / 8

    def best(g):
        z = g.cumsum()
        return round(z.max(), 1), z.argmax() + 1

    print(
        i,
        n.sum(),
        max(
            (*best(score(np.minimum(p * (1 + k / 128), 0.5))), k)
            for k in range(-64, 65)
        ),
        max(
            (*best(score(np.clip(p + k / 32768, 0.5 / 32768, 0.5))), k)
            for k in [-8, -4, -2, -1, 1, 2, 4, 8]
        ),
        "pure",
        next((i for i, b in enumerate(b) if b), -1),
    )
