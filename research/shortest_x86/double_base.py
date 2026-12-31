"""Sparse integer corrections to the frozen suffix reader's final forecast."""

import json
import subprocess
from pathlib import Path

import numpy as np

from .recurrence.search import BASE, build, model, r

MENU = (
    None,
    (2, 1, 0),
    (3, 1, 0),
    (5, 1, 0),
    (3, 2, 0),
    (5, 2, 0),
    (3, 2, 1),
    (3, 2, 2),
)


def terms(base, precision):
    # Low nibble is the binary exponent plus one. Zero means absent.
    atoms = {0: 0}
    for b in range(4 if base != 2 else 1):
        for a in range(6):
            n = 2**a * base**b
            if n <= 63:
                atoms[n] = 16 * b + a + 1
    sums = {}
    for x, i in atoms.items():
        for y, j in atoms.items():
            if x + y <= 63 and (precision >= 2 or not y):
                sums.setdefault(x + y, (i, j))
    return sums


def histogram(trace):
    p = trace["p"].astype(int)
    flip = p >= 16384
    folded = np.where(flip, 32767 - p, p)
    return np.bincount(folded * 2 + (trace["y"] ^ flip), minlength=32768).reshape(-1, 2)


def fit(hist, plan):
    base, precision, depth = plan
    atoms = terms(base, precision)
    # Alternative precision only pays for the second term where it is useful.
    choices = sorted({s * x for x in atoms for s in (-1, 1)}, key=lambda x: (abs(x), x))
    p = np.arange(16384) + 0.5
    costs = []
    for d in choices:
        q = p.copy()
        q[512:] += d
        loss = hist[:, 1] * np.log2(p / q) + hist[:, 0] * np.log2(
            (32768 - p) / (32768 - q)
        )
        costs.append(loss.reshape(32, 512).sum(axis=1))
    prices = np.array(costs)
    penalty = np.array(
        [8 if precision == 2 and all(atoms[abs(d)]) else 0 for d in choices]
    )
    index = (prices + penalty[:, None]).argmin(axis=0)
    ds = np.array(choices)[index]
    codes = []
    for d in ds.tolist():
        i, j = atoms[abs(d)]
        if not i:
            i, j = j, i
        codes.append(i + 64 * (d < 0) + 128 * bool(j))
        if j:
            codes.append(j)
    for _ in range(depth):
        codes = [(a - b) % 256 for a, b in zip(codes, [0] + codes)]
    return ds, codes, float(prices[index, np.arange(32)].sum())


def source(plan, codes):
    base, _, depth = plan
    update = "".join(f"t=acc{i}=(acc{i}+t)&255;" for i in range(depth))
    return f"""
static unsigned adjust(unsigned p){{
    static const unsigned char table[]={{{",".join(map(str, codes))}}};
    unsigned x=p<16384?p:32767-p, pos=0, acc0=0, acc1=0;
    int d=0;
    for(unsigned k=0;k<=x/512;k++){{
        unsigned more, neg=0;
        d=0;
        do {{
            unsigned t=table[pos++]; {update}
            if(t&64)neg=1;
            more=t&128;
            if(t&15){{
                unsigned a=1u<<((t&15)-1);
                for(unsigned b=(t>>4)&3;b;b--)a*={base};
                d+=a;
            }}
        }} while(more);
        if(neg)d=-d;
    }}
    return p<16384?p+d:p-d;
}}
"""


FREE = (None, (3, 3, 0), (5, 3, 0), (3, 3, 1), (3, 3, 2))


def run(w, incumbent, cache, menu=MENU, fallback=None):
    t = r.clock()
    w.mkdir()
    r.check(r.sha256(cache.read_bytes()).hexdigest() == BASE["forecast"])
    data = np.memmap(cache, dtype=[("p", "<u2"), ("file", "u1"), ("y", "u1")], mode="r")
    r.check(len(data) == r.N)
    hist = sum(histogram(chunk) for chunk in np.array_split(data, 32))
    certify(cache, w, menu)

    def emit(folder, plan):
        src, trie = model(None)
        (folder / "backoff.h").write_text(trie)
        if plan is None:
            (folder / "forecast").write_bytes(cache.read_bytes())
            return src
        ds, codes, _ = fit(hist, plan)
        code = source(plan, codes)
        p = np.arange(32768)
        expected = p + np.where(p < 16384, 1, -1) * ds[np.minimum(p, 32767 - p) // 512]
        return apply_map(w, data, src, code, expected)

    winner = build(w, incumbent, menu, custom=emit)
    if fallback is not None:
        row = json.loads((r.X / "vocabulary/cross4096.json").read_text())["rows"][0]
        blob = fallback.read_bytes()
        r.check(len(blob) == row["total"] and r.sha256(blob).hexdigest() == row["sha"])
        if row["total"] <= winner["total"]:
            winner = row
            (w / "winner.run").write_bytes(blob)
    image = w / "winner.run"
    r.check(r.sha256(image.read_bytes()).hexdigest() == winner["sha"])
    image.chmod(0o700)
    import resource

    result = {
        "winner": winner,
        "cost": r.elapsed(t),
        "parent_peak_kib": resource.getrusage(0).ru_maxrss,
        "child_peak_kib": resource.getrusage(-1).ru_maxrss,
    }
    (w / "screen.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def upper(n, exponent):
    """Round a positive dyadic upward to at most 65 significant bits."""
    shift = max(0, n.bit_length() - 64)
    return ((n + (1 << shift) - 1) >> shift, exponent + shift)


def product(x, y):
    return upper(x[0] * y[0], x[1] + y[1])


def gain_ceiling(hist, offsets):
    """Integer upper bound on ideal bits saved, over the supplied events."""
    acc = (1, 0)
    for p, counts in enumerate(hist):
        d = int(offsets[p // 512])
        if not d:
            continue
        for n, a, b in (
            (counts[1], 2 * p + 1, 2 * d),
            (counts[0], 65535 - 2 * p, -2 * d),
        ):
            if not n:
                continue
            # Observed probability ratio (a+b)/a. All rounding is upward.
            factor = (((a + b) << 64) + a - 1) // a, -64
            n = int(n)
            while n:
                if n & 1:
                    acc = product(acc, factor)
                factor = product(factor, factor)
                n >>= 1
    return (acc[0] - 1).bit_length() + acc[1]


def coded_counts(cache, *, include_skip=False):
    """Exclude inferred updates from the post-fit likelihood certificate."""
    import tempfile

    r.check(r.sha256(cache.read_bytes()).hexdigest() == BASE["forecast"])
    trace = np.memmap(
        cache, dtype=[("p", "<u2"), ("file", "u1"), ("y", "u1")], mode="r"
    )
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        r.reader_inputs(tmp)
        # Use exactly the same object field rules as the recoder.
        code = (r.X / "precision/trace.cpp").read_text()
        code = (
            code[: code.index("    Runs stat")]
            + """
        return fwrite(implied,1,sizeof obj,stdout)!=sizeof obj;
        }
        """
        )
        subprocess.run(
            [
                "g++",
                "-O2",
                "-I",
                tmp,
                "-I",
                r.X / "precision",
                "-x",
                "c++",
                "-",
                "-o",
                tmp / "mask",
            ],
            input=code.encode(),
            check=True,
        )
        with cache.open("rb") as f:
            mask = np.frombuffer(
                subprocess.check_output([tmp / "mask", "0", "8"], stdin=f), dtype="u1"
            )
    skip = mask.repeat(8).astype(bool)
    r.check(skip.sum() == 8064)
    counts = sum(histogram(chunk) for chunk in np.array_split(trace, 32))
    coded = counts - histogram(trace[-len(skip) :][skip])
    r.check(coded.sum() == 18014432 and coded.min() >= 0)
    if include_skip:
        return trace, counts, coded, skip
    return trace, counts, coded


def certify(cache, folder, menu=MENU):
    start = r.clock()
    trace, counts, coded = coded_counts(cache)
    bounds = []
    for plan in menu[1:]:
        ds, codes, loss = fit(counts, plan)
        bounds.append(
            {
                "plan": plan,
                "full_bits": loss,
                "prefix_bits": fit(histogram(trace[:524288]), plan)[2],
                "codes": codes,
                "adjustments": ds.tolist(),
                "ceiling_bits": gain_ceiling(coded, ds),
                "table_bytes": len(codes),
            }
        )
    report = {
        "forecast": BASE["forecast"],
        "coded": int(coded.sum()),
        "bounds": bounds,
        "relaxation": relaxed_bound(coded),
        "cost": r.elapsed(start),
    }
    (folder / "bounds.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def relaxed_bound(hist):
    """All real offsets in [-63,63], with bin zero fixed.

    For log likelihood L in nats and any integer anchor a, concavity gives
    L(d) - L(a) <= (d-a)L'(a). Round derivative endpoints outwards.
    ln 2 > 2/3, so 3/2 converts any nonnegative slack to an upper bit bound.
    Floating point selects anchors only. Every legal anchor gives a bound.
    """
    scale = 1 << 50
    anchors = [0]
    slack = 0
    for k in range(1, 32):
        start = 512 * k
        part = hist[start : start + 512]
        p = np.arange(start, start + 512) + 0.5
        a = int(
            min(
                range(-63, 64),
                key=lambda d: abs(
                    (part[:, 1] / (p + d) - part[:, 0] / (32768 - p - d)).sum()
                ),
            )
        )
        anchors.append(a)
        lo = hi = 0
        for i, (zero, one) in enumerate(part):
            u = 2 * (start + i + a) + 1
            for n, den in [(int(one), u), (-int(zero), 65536 - u)]:
                lo += (2 * n * scale) // den
                hi -= (-2 * n * scale) // den
        slack += max(0, (-63 - a) * lo, (63 - a) * hi)
    cap = gain_ceiling(hist, anchors)
    return {
        "anchors": anchors,
        "anchor_bits": cap,
        "slack_scaled": slack,
        "scale": scale,
        "ceiling_bits": cap + (3 * slack + 2 * scale - 1) // (2 * scale),
    }


def apply_map(w, data, src, code, expected):
    # Verify all possible reader inputs against the encoder before recoding.
    check = (
        code
        + """
#include <stdio.h>
int main(){for(unsigned i=0;i<32768;i++){unsigned x=adjust(i);fwrite(&x,4,1,stdout);}}
"""
    )
    subprocess.run(
        ["g++", "-O2", "-x", "c++", "-", "-o", w / "check"],
        input=check.encode(),
        check=True,
    )
    lut = np.frombuffer(subprocess.check_output([w / "check"]), dtype="<u4")
    r.check(np.array_equal(lut, expected) and lut.max() < 32768)
    out = np.memmap(w / "forecast", dtype=data.dtype, mode="w+", shape=data.shape)
    out[:] = data
    for chunk in np.array_split(out, 32):
        chunk["p"] = lut[chunk["p"]]
    out.flush()
    old = "return v>32767?32767:v;"
    r.check(src.count(old) == 1)
    return code + src.replace(old, "return adjust(v>32767?32767:v);")
