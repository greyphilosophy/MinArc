"""Separate complementary forecast errors on pinned causal event streams."""

import json
import resource
import subprocess

import numpy as np

from .double_base import coded_counts
from .recurrence.search import BASE, build, model, r

N = 32768
P = np.arange(N)
CACHE = {
    BASE["forecast"],
    "a46b51b539f41f5b1d855b4006a101b6141026f40fb20072274d61900aae74aa",
    "11832afd78e9a48acd08956a2bd094708e0bffe53a6d3228d8459860f38ff6ff",
}


def histograms(trace, skip):
    # Axes are block parity, rising confidence, forecast, actual bit.
    hist = np.zeros(8 * N, dtype=np.int64)
    rising = np.zeros(len(trace), dtype=np.uint8)
    prev = 0
    for start in range(0, len(trace), 65536):
        chunk = trace[start : start + 65536]
        p = chunk["p"].astype(np.int64)
        confidence = abs(2 * p - 32767)
        up = confidence > np.r_[prev, confidence[:-1]]
        prev = confidence[-1]
        rising[start : start + len(p)] = up
        key = (((start // 65536 % 2) * 2 + up) * N + p) * 2 + chunk["y"]
        offset = start - (len(trace) - len(skip))
        if offset + len(p) > 0:
            key = key.copy()
            key[max(0, -offset) :][skip[max(0, offset) : offset + len(p)]] = 8 * N
        hist += np.bincount(key, minlength=8 * N)[: 8 * N]
    r.check(hist.sum() == len(trace) - skip.sum())
    return hist.reshape(2, 2, N, 2), rising


def fold(h):
    return h[: N // 2] + h[N // 2 :][::-1, ::-1]


def loss(h, q):
    # Zero observed mass contributes zero, including at endpoints.
    z, o = h.T
    return -float(
        o @ np.log2(np.where(o, q, 1.0)) + z @ np.log2(np.where(z, 1.0 - q, 1.0))
    )


def fit(h, prior=0):
    n = h.sum(axis=1)
    ref = (P[: len(h)] + 0.5) / N
    return np.divide(
        h[:, 1] + prior * ref, n + prior, out=ref.copy(), where=n + prior > 0
    )


def grid_loss(h, q):
    z, o = h.T
    return -(o * np.log2((q + 0.5) / N) + z * np.log2((N - 0.5 - q) / N))


def nearest(h, q):
    # Compare both odd-grid neighbors of the continuous optimum.
    a = np.clip(np.floor(q * N - 0.5).astype(int), 0, N - 1)
    b = np.minimum(a + 1, N - 1)
    return np.where(grid_loss(h, a) <= grid_loss(h, b), a, b)


def oracle(hist):
    a, b = hist.sum(axis=1)
    h = a + b
    f = fold(h)
    base = grid_loss(h, P).sum()
    totals = {
        "base": float(base),
        "folded": loss(f, fit(f)),
        "unfolded": loss(h, fit(h)),
        "folded_grid": float(grid_loss(f, nearest(f, fit(f))).sum()),
        "unfolded_grid": float(grid_loss(h, nearest(h, fit(h))).sum()),
        "directional": sum(loss(t, fit(t)) for t in hist.sum(axis=0)),
    }
    checks = []
    for strength in (16, 256, 4096):
        # Two-way validation by alternating 65536-event blocks.
        folded = raw = 0.0
        for train, test in [(a, b), (b, a)]:
            folded += loss(fold(test), fit(fold(train), strength))
            raw += loss(test, fit(train, strength))
        checks.append(
            {
                "prior": strength,
                "folded": folded,
                "unfolded": raw,
                "gain_bits": folded - raw,
                "vs_base_bits": float(base) - raw,
            }
        )
    return {
        "bits": totals,
        "asymmetry_bytes": (totals["folded"] - totals["unfolded"]) / 8,
        "validation": checks,
    }


def inputs(cache, others):
    trace, _, coded, skip = coded_counts(cache, include_skip=True)
    hist, rising = histograms(trace, skip)
    r.check(np.array_equal(fold(hist.sum(axis=(0, 1))), coded))
    records = {BASE["forecast"]: oracle(hist)}
    for path in others:
        pin = r.sha256(path.read_bytes()).hexdigest()
        r.check(pin in CACHE)
        if pin in records:
            continue
        other = np.memmap(path, dtype=trace.dtype, mode="r")
        r.check(len(other) == len(trace) and other["p"].max() < N)
        for key in ("file", "y"):
            r.check(np.array_equal(other[key], trace[key]))
        records[pin] = oracle(histograms(other, skip)[0])
    return trace, hist, rising, records


def interval(values):
    """Maximum nonempty subarray. Prefer the earliest end on ties."""
    prefix = np.r_[0.0, np.cumsum(values)]
    ends = prefix[1:] - np.minimum.accumulate(prefix[:-1])
    b = int(ends.argmax()) + 1
    a = int(prefix[:b].argmin())
    return float(ends[b - 1]), a, b


def delta_scores(h, ds):
    base = grid_loss(h, P)
    result = {}
    for d in ds:
        q = P + d
        valid = (q >= 0) & (q < N)
        result[d] = np.where(valid, base - grid_loss(h, np.clip(q, 0, N - 1)), -1e12)
    return result


DELTAS = tuple(
    s * d
    for d in (1, 2, 3, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)
    for s in (-1, 1)
)


def best_shift(scores, blocked=None):
    return max(
        (*interval(v if blocked is None else np.where(blocked, -1e12, v)), d)
        for d, v in scores.items()
    )


def rule(a, b, d, mode=2, step=1):
    # mode 2 is unconditional, 0 is non-rising and 1 is rising.
    return tuple(int(x) for x in (a, b, d, mode, step))


def fit_plans(h):
    raw = h.sum(axis=0)
    scores = delta_scores(raw, DELTAS)
    _, a, b, d = best_shift(scores)
    plans = {"calibration": [rule(a, b, d)]}
    # Mirrored intervals, with both the even and odd components active.
    tail = (-4, -3, -2, -1, 1, 2, 3, 4)
    _, a, b, l, u = max(
        (*interval(scores[l][: N // 2] + scores[u][::-1][: N // 2]), l, u)
        for l in tail
        for u in tail
        if abs(l) != abs(u)
    )
    plans["decomposition"] = [rule(a, b, l), rule(N - b, N - a, u)]
    blocked = np.zeros(N, dtype=bool)
    segments = []
    for _ in range(4):
        gain, a, b, d = best_shift(scores, blocked)
        if gain <= 8:
            break
        segments.append(rule(a, b, d))
        blocked[a:b] = True
    plans["partitions"] = segments
    direction = []
    for mode in range(2):
        _, a, b, d = best_shift(delta_scores(h[mode], DELTAS))
        direction.append(rule(a, b, d, mode))
    plans["direction"] = direction
    # Allocate an independent quantization step and rounding direction
    # to one interval on each side, keeping native precision elsewhere.
    choices = []
    base = grid_loss(raw, P)
    for start in (0, N // 2):
        candidates = []
        for step in (2, 4, 8, 16, 32, 64, 128, 256, 512, 1024):
            for bias in (0, step // 2, step - 1):
                q = (P // step) * step + bias
                gain, a, b = interval(
                    (base - grid_loss(raw, q))[start : start + N // 2]
                )
                candidates.append((gain, rule(start + a, start + b, bias, 2, step)))
        choices.append(max(candidates)[1])
    plans["precision"] = choices
    # Rank overlapping proposals by standalone gain. Take the best first
    # and admit only disjoint subsequent predicates.
    ranked = []
    for part in {x for plan in plans.values() for x in plan}:
        lut = table([part])
        gain = sum((grid_loss(t, P) - grid_loss(t, q)).sum() for t, q in zip(h, lut))
        if gain > 0:
            ranked.append((float(gain), part))
    joint = []
    for _, part in sorted(ranked, reverse=True):
        a, b, _, m, _ = part
        if all(
            b <= c or e <= a or (m != 2 and f != 2 and m != f)
            for c, e, _, f, _ in joint
        ):
            joint.append(part)
    plans["joint"] = joint
    return plans


def table(plan):
    lut = np.tile(P, (2, 1))
    used = np.zeros_like(lut, dtype=bool)
    for a, b, d, m, step in plan:
        r.check(0 <= a < b <= N and m in (0, 1, 2) and step > 0)
        for j in range(2) if m == 2 else [m]:
            r.check(not used[j, a:b].any())
            used[j, a:b] = True
            lut[j, a:b] = P[a:b] // step * step + d
    r.check(lut.min() >= 0 and lut.max() < N)
    return lut


def source(plan, form="branch"):
    if form != "branch":
        ((a, b, d, m, step),) = plan
        r.check(m == 2 and step == 1 and form in ("multiply", "subtract"))
        if form == "multiply":
            expr = f"p+({d})*(p-{a}u<{b - a}u)"
        else:
            expr = f"p+({d})-({d})*(p-{a}u>={b - a}u)"
        return "static unsigned adjust(unsigned p,unsigned up){return " + expr + ";}\n"

    lines = []
    for a, b, d, m, step in plan:
        cond = "" if m == 2 else f"up=={m} && "
        lines.append(f"if({cond}p-{a}u<{b - a}u)return p/{step}u*{step}u+({d});")
    return (
        "static unsigned adjust(unsigned p,unsigned up){\n"
        + "\n".join(lines)
        + "\nreturn p;}\n"
    )


def emit_model(w, trace, rising, plan, form="branch"):
    src, trie = model(None)
    (w / "backoff.h").write_text(trie)
    if plan is None:
        (w / "forecast").write_bytes(trace.tobytes())
        return src
    code = source(plan, form)
    probe = (
        code
        + """
#include <stdio.h>
int main(){for(unsigned j=0;j<2;j++)for(unsigned p=0;p<32768;p++){
 unsigned q=adjust(p,j); fwrite(&q,4,1,stdout);}}
"""
    )
    subprocess.run(
        ["g++", "-O2", "-x", "c++", "-", "-o", w / "check"],
        input=probe.encode(),
        check=True,
    )
    lut = np.frombuffer(subprocess.check_output([w / "check"]), dtype="<u4").reshape(
        2, N
    )
    r.check(np.array_equal(lut, table(plan)))
    out = np.memmap(w / "forecast", mode="w+", dtype=trace.dtype, shape=trace.shape)
    for i in range(0, len(trace), 262144):
        sl = slice(i, i + 262144)
        out[sl] = trace[sl]
        out["p"][sl] = lut[rising[sl], trace["p"][sl]]
    out.flush()
    old = "return v>32767?32767:v;"
    r.check(src.count(old) == 1)
    if any(x[3] != 2 for x in plan):
        r.check(src.count("struct Expert {") == 1)
        src = src.replace(
            "struct Expert {", "struct Expert { unsigned previousConfidence=0;"
        )
        body = """v=v>32767?32767:v;
        unsigned c=v<16384?32767-2*v:2*v-32767;
        unsigned up=c>previousConfidence;
        previousConfidence=c;
        return adjust(v,up);"""
    else:
        body = "return adjust(v>32767?32767:v,0);"
    return code + src.replace(old, body)


def validation(hist, plans):
    def gain(h, plan):
        return float(
            sum(
                (grid_loss(t, P) - grid_loss(t, q)).sum()
                for t, q in zip(h, table(plan), strict=True)
            )
        )

    split = [fit_plans(h) for h in hist]
    return {
        name: {
            "fit_bits": gain(hist.sum(axis=0), plan),
            "validation_bits": sum(gain(hist[i], split[1 - i][name]) for i in (0, 1)),
        }
        for name, plan in plans.items()
    }


def run(w, incumbent, cache, *others):
    start = r.clock()
    w.mkdir()
    trace, h, rising, records = inputs(cache, others)
    plans = fit_plans(h.sum(axis=0))
    report = {
        "oracles": records,
        "plans": plans,
        "validation": validation(h, plans),
        "setup": r.elapsed(start),
    }
    path = w / "oracle.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(plans, flush=True)

    def emit(folder, key):
        if key in ("multiply", "subtract"):
            return emit_model(folder, trace, rising, plans["calibration"], key)
        return emit_model(folder, trace, rising, plans.get(key))

    winner = build(w, incumbent, [None, "multiply", "subtract", *plans], custom=emit)
    exe = w / "winner.run"
    r.check(r.sha256(exe.read_bytes()).hexdigest() == winner["sha"])
    exe.chmod(0o700)
    report.update(
        winner=winner,
        cost=r.elapsed(start),
        parent_peak_kib=resource.getrusage(0).ru_maxrss,
        child_peak_kib=resource.getrusage(-1).ru_maxrss,
    )
    path.write_text(json.dumps(report, indent=2) + "\n")
    return report
