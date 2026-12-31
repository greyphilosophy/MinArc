"""Bound arbitrary V1 programs and solve a framed sublanguage exactly."""

import argparse, json, platform, struct, subprocess
from collections import Counter
from pathlib import Path
from .bench import clock, digest, elapsed, replay, s

BLOCK = 4096


def floor(n):
    # capacity(0), capacity(1), then the same recurrence as Capacity.lean.
    a, b, k = 0, 0, 0
    while a < n:
        a, b = b, max(a + b, 1 if k == 0 else 255)
        k += 1
    return k


def ungray(x):
    x ^= x >> 1
    x ^= x >> 2
    return x ^ (x >> 4)


GRAY = bytes(map(ungray, range(256)))


def seeds(x):
    yield b"", x
    yield bytes([7]), x[::-1]
    from itertools import accumulate

    yield bytes([8]), bytes(v & 255 for v in accumulate(x))
    yield bytes([9]), bytes((a - b) & 255 for a, b in zip(x, b"\0" + x))
    yield bytes([10]), x[-1:] + x[:-1]
    yield bytes([11]), x.translate(GRAY)
    yield bytes([15]), bytes(a ^ b for a, b in zip(x, b"\0" + x))


def group(n):
    q, r = divmod(n, 255)
    return 3 * q + (0 if not r else 2 if r == 1 else 3)


def solve(x):
    if not x:
        return b""
    # Try every cut between byte/run prefix and a final literal (or EOF).
    n = len(x)
    best, cut = n + 1, 0
    paid = start = 0
    for i, b in enumerate(x):
        if i and b != x[i - 1]:
            paid += group(i - start)
            start = i
        cost = paid + group(i + 1 - start) + (n - i if i + 1 < n else 0)
        if cost < best:
            best, cut = cost, i + 1
    p = bytearray()
    i = 0
    while i < cut:
        j = i + 1
        while j < cut and j - i < 255 and x[j] == x[i]:
            j += 1
        p.extend((1, x[i]) if j - i == 1 else (2, j - i, x[i]))
        i = j
    if cut < n:
        p.append(0)
        p.extend(x[cut:])
    if len(p) != best:
        raise ValueError("prefix cost")
    return bytes(p)


def audit(x):
    # Independent shortest paths, including every legal nonempty run.
    n = len(x)
    d = [0] * (n + 1)
    end = n
    for i in range(n - 1, -1, -1):
        if i + 1 < n and x[i] != x[i + 1]:
            end = i + 1
        d[i] = min(n - i + 1, 2 + d[i + 1], 3 + min(d[i + 1 : min(end, i + 255) + 1]))
    return d[0]


def block(x, counts, validate):
    outer = b""
    best = None
    while True:
        lower = len(outer) + floor(len(x))
        for op, seed in seeds(x):
            bound = lower + len(op)
            skip = best is not None and bound >= len(best)
            counts["excluded" if skip else "searched"] += 1
            if skip and not validate:
                continue
            p = outer + op + solve(seed)
            if len(p) < bound or (
                validate and len(p) != len(outer) + len(op) + audit(seed)
            ):
                raise ValueError("optimality mismatch")
            if best is None or len(p) < len(best):
                if skip:
                    raise ValueError("incorrect exclusion")
                best = p
        m = len(x) // 2
        if not m or x[:m] != x[m:]:
            return best
        outer += bytes([4, 3])
        x = x[:m]


def search(raw, validate=False):
    start = clock()
    old, legacy = s.choose(raw)
    legacy_cost = elapsed(start)
    t = clock()
    counts = Counter()
    packet = bytearray()
    lower = 0
    for i in range(0, len(raw), BLOCK):
        x = raw[i : i + BLOCK]
        p = block(x, counts, validate)
        packet.extend(struct.pack("<H", len(p)))
        packet.extend(p)
        lower += floor(len(x))
    blob = s.image(bytes(packet), "primitive")
    framing = 2 * ((len(raw) + BLOCK - 1) // BLOCK)
    fixed = len(blob) - len(packet)
    build = elapsed(t)
    row = dict(
        target=digest(raw),
        input_bytes=len(raw),
        v1_whole_floor=floor(len(raw)),
        framed_lower=fixed + framing + lower,
        elf=s.HEADER,
        reader=fixed - s.HEADER - 8,
        packet_length=8,
        frames=framing,
        programs=len(packet) - framing,
        counts=counts,
        primitive_min=len(blob),
        primitive_sha=digest(blob),
        validated=validate,
        build=build,
        legacy=legacy,
        legacy_build=legacy_cost,
        legacy_size=len(old),
        primitive_decode=replay(blob, raw),
        legacy_decode=replay(old, raw),
        total=min(len(blob), len(old)),
        combined=elapsed(start),
    )
    return (blob if len(blob) < len(old) else old), blob, row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    args.out.mkdir()
    winner, primitive, row = search(args.input.read_bytes(), args.validate)
    s.write(args.out / "winner.run", winner)
    s.write(args.out / "primitive.run", primitive)
    row.update(
        python=platform.python_version(),
        gcc=subprocess.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
    )
    (args.out / "report.json").write_text(json.dumps(row, indent=2) + "\n")
    print(row["total"])


if __name__ == "__main__":
    main()
