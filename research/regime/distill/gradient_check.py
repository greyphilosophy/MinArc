"""Finite-difference audit of the smooth recurrence on a small trajectory."""

import math
from random import Random

rng = Random(4729)
samples = [
    (
        [rng.uniform(-3, 3) for _ in range(4)],
        rng.randrange(2),
        rng.random(),
        rng.choice([0, 1]),
    )
    for i in range(100)
]


def objective(x):
    w = [0.0] * 4
    trace = []
    loss = 0
    for f, y, t, b in samples:
        z = sum(a * c for a, c in zip(w, f))
        q = 1 / (1 + math.exp(-z))
        loss -= t * math.log(q) + (1 - t) * math.log1p(-q)
        r = 0.01 * (1 + b * x)
        w = [a + r * (y - q) * v for a, v in zip(w, f)]
        trace.append((f, y, t, b, q, r))
    g = [0.0] * 4
    dl = 0
    for f, y, t, b, q, r in reversed(trace):
        u = sum(v * a for a, v in zip(g, f))
        dl += 0.01 * b * (y - q) * u
        dx = q - t - r * q * (1 - q) * u
        g = [a + dx * v for a, v in zip(g, f)]
    return loss, dl


for center in (-0.5, 0, 0.5):
    eps = 1.0e-5
    exact = objective(center)[1]
    estimate = (objective(center + eps)[0] - objective(center - eps)[0]) / (2 * eps)
    if abs(exact - estimate) > 1e-7:
        raise ValueError((exact, estimate))
    print(center, exact, estimate)
