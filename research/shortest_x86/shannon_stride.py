"""Search nonadjacent equal-width bands sharing a signed forecast correction."""

import json
import subprocess

import numpy as np

from .double_base import apply_map, coded_counts
from .recurrence.search import BASE, build, model, r

DELTAS = tuple(
    s * d for d in (1, 2, 3, 4, 8, 16, 32, 64, 128, 256, 512, 1024) for s in (-1, 1)
)
WIDTHS = (1, 2, 4)
STEPS = (2, 3, 4, 5, 8, 16, 32, 64, 128, 256, 512)
REPEATS = (2, 4, 8)


def indices(rule):
    start, width, stride, count, _ = rule
    return [start + i * stride + j for i in range(count) for j in range(width)]


def screen(
    hist, widths=WIDTHS, steps=STEPS, repeats=REPEATS, deltas=DELTAS, *, balanced=False
):
    """Rank all legal starts. Keep one proposal per width per objective for exact evaluation."""
    n = len(hist)
    p = np.arange(n) + 0.5
    ranked = {}
    tried = 0
    for d in deltas:
        # Stay on the folded side, excluding every rule that would need clipping.
        left, right = max(0, -d), min(n, n - d)
        if left >= right:
            continue
        x = p[left:right]
        z, o = hist[left:right].T
        gains = o * np.log2((x + d) / x) + z * np.log2((32768 - x - d) / (32768 - x))
        acc = np.concatenate(([0.0], np.cumsum(gains)))
        for w in widths:
            bands = acc[w:] - acc[:-w]
            for step in steps:
                stride = w * step
                for count in repeats:
                    size = len(bands) - (count - 1) * stride
                    if size <= 0:
                        continue
                    parts = [
                        bands[i * stride : i * stride + size] for i in range(count)
                    ]
                    scores = sum(parts)
                    if balanced:
                        worst = np.minimum.reduce(parts)
                        i = int(worst.argmax())
                        key = ("minimum", w)
                        if key not in ranked or worst[i] > ranked[key][0]:
                            ranked[key] = (
                                float(worst[i]),
                                (i + left, w, stride, count, d),
                            )
                    tried += size
                    j = int(scores.argmax())
                    if w not in ranked or scores[j] > ranked[w][0]:
                        ranked[w] = (float(scores[j]), (j + left, w, stride, count, d))
    return tried, list(ranked.values())


def certify(hist, ranked):
    # Send every affected bin, including individual losses, to Lean.
    lines = []
    for _, rule in ranked:
        line = []
        for p in indices(rule):
            line.extend((p, p + rule[-1], *hist[p]))
        lines.append(" ".join(map(str, line)))
    result = subprocess.check_output(
        [
            "lean",
            "-DwarningAsError=true",
            "--run",
            r.X.parents[1] / "proofs/ShannonStride.lean",
        ],
        input="".join(x + "\n" for x in lines).encode(),
    )
    return list(map(int, result.split()))


def render(rule):
    a, w, s, n, d = rule
    points = indices(rule)
    r.check(
        0 <= a
        and 0 < w < s
        and n >= 2
        and points[-1] < 16384
        and a + d >= 0
        and points[-1] + d < 16384
    )
    lut = np.arange(32768)
    for p in points:
        lut[p] += d
        lut[32767 - p] -= d
    code = f"""static unsigned adjust(unsigned p){{
    unsigned x=p<16384?p:32767-p, t=x-{a}u;
    if(t<{s * n}u && t%{s}u<{w}u)x+=({d});
    return p<16384?x:32767-x;
}}
"""
    return code, lut


def run(w, incumbent, cache):
    start = r.clock()
    w.mkdir()
    trace, _, hist = coded_counts(cache)
    tried, ranked = screen(hist, balanced=True)
    evaluations = []
    for score, rule in ranked:
        a, width, s, n, d = rule
        evaluations.append((score, rule))
        evaluations.extend((0, (a + i * s, width, s, 1, d)) for i in range(n))
    gains = iter(certify(hist, evaluations))
    menu = [None]
    rows = []
    for i, (score, rule) in enumerate(ranked):
        gain = next(gains)
        per_band = [next(gains) for _ in range(rule[3])]
        objective = "minimum" if i % 2 == 0 else "total"
        rows.append(
            dict(
                rule=rule,
                objective=objective,
                estimated_score=score,
                strict_bits=gain,
                band_bits=per_band,
            )
        )
        if (
            gain >= 1
            and rule not in menu
            and (objective == "total" or min(per_band) >= 1)
        ):
            menu.append(rule)
    r.check(next(gains, None) is None)
    report = dict(
        forecast=BASE["forecast"],
        coded=int(hist.sum()),
        tried=tried,
        finalists=rows,
        discovery=r.elapsed(start),
    )
    path = w / "stride.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(rows, flush=True)

    def emit(folder, plan):
        src, trie = model(None)
        (folder / "backoff.h").write_text(trie)
        if plan is None:
            (folder / "forecast").write_bytes(cache.read_bytes())
            return src
        return apply_map(folder, trace, src, *render(plan))

    winner = build(w, incumbent, menu, custom=emit)
    r.check(r.sha256((w / "winner.run").read_bytes()).hexdigest() == winner["sha"])
    report.update(winner=winner, cost=r.elapsed(start))
    path.write_text(json.dumps(report, indent=2) + "\n")
    return report
