"""Exact exception budgets for a bounded block grammar."""

import argparse, json, struct
from pathlib import Path
import numpy as np
from .bench import BLOCK, PLANS, transform, replay, clock, elapsed, digest, s


def cost(n, k, e):
    return 3 + (n * (k + (k < 8)) + (8 - k) * e + 7) // 8


def allow(n, k, cap):
    """Largest exception count giving a strict win. -1 means impossible."""
    if k == 8:
        return n if n + 3 < cap else -1
    return max(-1, min(n, (8 * (cap - 4) - n * (k + 1)) // (8 - k)))


def residual(data, plan):
    x = np.frombuffer(transform(data, plan), dtype=np.uint8)
    return (x << 1) ^ ((x >> 7) * 255)


def encode(x, plan, k):
    head = bytes((*plan, k))
    if k == 8:
        return head + x.tobytes()
    escape = x >= (1 << k)
    bits = np.unpackbits(x[:, None], axis=1, bitorder="little")
    present = (np.arange(8) < k) | escape[:, None]
    stream = np.column_stack((escape, bits))[
        np.column_stack((np.ones(len(x), bool), present))
    ]
    return head + np.packbits(stream, bitorder="little").tobytes()


def prices(x):
    cumulative = np.cumsum(np.bincount(x, minlength=256))
    return [cost(len(x), k, len(x) - int(cumulative[(1 << k) - 1])) for k in range(9)]


def bounds(block, limit=16384):
    """Each missing residual can add zero or one exception."""
    n = len(block)
    seen = block[:limit]
    low = high = n + 3
    for plan in PLANS:
        hist = np.cumsum(np.bincount(residual(seen, plan), minlength=256))
        for k in range(8):
            e = len(seen) - int(hist[(1 << k) - 1])
            low = min(low, cost(n, k, e))
            high = min(high, cost(n, k, e + n - len(seen)))
    return low, high


def solve(block):
    # Raw width provides a real feasible ceiling. All ties keep the first plan.
    n = len(block)
    best = (n + 3, 0, 8)
    skipped = 0
    for i, plan in enumerate(PLANS):
        partial = residual(block[:8192], plan)
        low = prices(partial)
        if len(partial) < n:
            # Causal differences preserve the prefix. Remaining exceptions >= 0.
            low = [
                cost(n, k, int(np.count_nonzero(partial >= (1 << k)))) for k in range(8)
            ] + [n + 3]
            if min(low) >= best[0]:
                skipped += 1
                continue
            low = prices(residual(block, plan))
        candidate = min((v, i, k) for k, v in enumerate(low))
        if candidate[0] < best[0]:
            best = candidate
    return (*best, skipped)


def search(data, validate=False):
    start = clock()
    old, base = s.choose(data)
    fixed = s.HEADER + 16 + len(s.compile_reader("derived")[1])
    blocks = [data[i : i + BLOCK] for i in range(0, len(data), BLOCK)]
    limits = [bounds(block) for block in blocks]
    lower = fixed + sum(x for x, _ in limits)
    upper = fixed + sum(y for _, y in limits)
    verdict = (
        "excluded"
        if lower >= len(old)
        else "guaranteed" if upper < len(old) else "open"
    )
    screen = elapsed(start)
    report = dict(
        input=digest(data),
        length=len(data),
        fixed=fixed,
        base=base,
        lower=lower,
        upper=upper,
        verdict=verdict,
        screen=screen,
    )
    if verdict == "excluded" and not validate:
        return old, dict(report, total=len(old), legacy_decode=replay(old, data))
    rows = []
    for block in blocks:
        rows.append(solve(block))
    predicted = fixed + sum(row[0] for row in rows)
    if not lower <= predicted <= upper:
        raise ValueError("unsound bounds")
    decision = elapsed(start)
    if predicted >= len(old) and not validate:
        return old, dict(
            report,
            total=len(old),
            rows=rows,
            derived=predicted,
            decision=decision,
            legacy_decode=replay(old, data),
        )
    t = clock()
    # Validation deliberately materializes the losing alternative too.
    parts = []
    for block, (price, i, k, _) in zip(blocks, rows, strict=True):
        x = residual(block, PLANS[i])
        part = encode(x, PLANS[i], k)
        if len(part) != price:
            raise ValueError("bound mismatch")
        parts.append(part)
    blob = s.image(struct.pack("<Q", len(data)) + b"".join(parts), "derived")
    if len(blob) != predicted:
        raise ValueError("ELF mismatch")
    build = elapsed(t)
    result = dict(
        report,
        rows=rows,
        derived=predicted,
        decision=decision,
        build=build,
        derived_decode=replay(blob, data),
        legacy_decode=replay(old, data),
        total=min(len(old), predicted),
    )
    return (blob if predicted < len(old) else old), result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--validate", action="store_true")
    args = p.parse_args()
    args.out.mkdir()
    winner, row = search(args.input.read_bytes(), args.validate)
    s.write(args.out / "winner.run", winner)
    (args.out / "report.json").write_text(json.dumps(row, indent=2) + "\n")
    print(row["total"])


if __name__ == "__main__":
    main()
