"""Derive decoder budgets for static corrections on the pinned suffix trace."""

import argparse
import json
import math
import subprocess
from bisect import bisect_right
from itertools import accumulate, product
from pathlib import Path

from ..recurrence.search import BASE, r

HERE = Path(__file__).resolve().parent
LARGE = json.loads((HERE.parent / "followers/rebuild.json").read_text())["winner"]
TEACHERS = {x["forecast"]: x for x in (BASE, LARGE)}
SCALE = 1 << 24
FIXED = BASE["geo"] + 19102
MENU = list(product((1, 4, 16), (1 << i for i in range(17, -1, -1))))


def bands(gains):
    """Discharge a whole support-size band or leave it open for fitting."""
    n = len(gains)
    if not n or n & (n - 1) or gains[-1] < 0 or sorted(gains, reverse=True) != gains:
        raise ValueError("expected descending nonnegative gains for power-of-two cells")
    sums = list(accumulate(gains, initial=0))
    witnesses, unresolved = [], []
    lo = 1
    while lo <= n:
        hi = 1 if lo == 1 else 2 * (lo - 1)
        d = (n // hi).bit_length() - 1
        price = (15 + 4 * d) * (SCALE // 4)
        slope = min(price, gains[lo - 1])
        j = bisect_right(gains, -slope, key=lambda x: -x)
        excess = sums[j] - j * slope
        if excess <= lo * (price - slope):
            witnesses.append([lo, hi, d, slope, excess])
        else:
            unresolved.append([lo, hi])
        lo = hi + 1
    return witnesses, unresolved


def tail_cuts(gains, base, budget):
    """Find the first unaffordable k on each dyadic band using a supporting slope."""
    n = len(gains)
    sums = list(accumulate(gains, initial=0))
    cuts = []
    lo = 1
    while lo <= n:
        hi = 1 if lo == 1 else 2 * (lo - 1)
        d = (n // hi).bit_length() - 1
        price = (15 + 4*d) * (SCALE // 4)
        # At k, the discrete derivative from the right is price-gains[k].
        # Search only the nondecreasing half of the lower cost curve.
        left = max(lo, bisect_right(gains, -price, key=lambda x: -x))
        right = hi + 1
        while left < right:
            k = (left + right) // 2
            if base + k * price - sums[k] >= budget:
                right = k
            else:
                left = k + 1
        if left <= hi:
            slope = gains[left] if left < n else 0
            excess = sums[left] - left * slope
            if slope > price or budget + excess > base + left * (price - slope):
                raise ValueError("invalid pruning witness")
            cuts.append([left, hi, d, slope, excess])
        lo = hi + 1
    return cuts


def rank_intervals(gains, base, budget):
    """Conservative fixed-length rank price via downward-rounded subset counts.

    z * 2**e <= C(n,k)*15**k. Retain only the leading 64 bits. No
    floating point or assumed monotonicity of rounded byte counts.
    """
    n = len(gains)
    z, e, payload = 1, 0, base
    start = None
    for k, gain in enumerate(gains, 1):
        # Rescale before division when the cardinality starts decreasing.
        restore = min(e, k.bit_length())
        z <<= restore
        e -= restore
        z = z * (n-k+1) * 15 // k
        shift = max(0, z.bit_length()-64)
        z >>= shift
        e += shift
        payload -= gain
        if not z:
            raise ValueError("lost rank lower bound")
        bits = (z-1).bit_length() + e
        floor = ceil_bytes(payload) + (bits+7)//8
        if floor * 8 * SCALE < budget:
            if start is None:
                start = k
        elif start is not None:
            yield [start, k-1]
            start = None
    if start is not None:
        yield [start, n]


def remaining(n, cuts):
    start = 1
    for lo, hi, *_ in cuts:
        if start < lo:
            yield [start, lo - 1]
        start = hi + 1
    if start <= n:
        yield [start, n]


def points(gains, base, unresolved):
    """Refine small inconclusive bands using the actual byte-rounded rank."""
    result = []
    for lo, hi in unresolved:
        if hi > 32:
            continue
        for k in range(lo, hi+1):
            gain = sum(gains[:k])
            count = math.comb(len(gains), k) * 15**k
            price = ((count-1).bit_length()+7)//8
            replay = ceil_bytes(base-gain) + price < ceil_bytes(base)
            result.append([k, gain, price, replay])
    return result


def rows(lines, budget):
    baseline = None
    for (grid, n), line in zip(MENU, lines, strict=True):
        g, width, base, best, *gains = map(int, line.split())
        if baseline is None:
            baseline = base
        if ((g, width) != (grid, n) or len(gains) != n or base != baseline
                or best < 0 or best + sum(gains) != base):
            raise ValueError("incomplete or inconsistent envelope")
        proof, unresolved = bands(gains)
        yield dict(grid=g, width=n, base=base, best=best, largest=gains[0], proof=proof,
                   unresolved=unresolved, points=points(gains, base, unresolved),
                   budget=budget, cuts=tail_cuts(gains, base, budget),
                   rank_intervals=list(rank_intervals(gains, base, budget)))


def ceil_bytes(units):
    return -(-units // (8 * SCALE))


def jobs(records, target, packed_floor=0):
    """Inclusive support intervals. Zero is safe for unknown packed reader costs."""
    if any(type(x) is not int or x < 0 for x in (target, packed_floor)):
        raise ValueError("nonnegative byte counts required")
    for row in records:
        n = row["width"]
        dense = ceil_bytes(row["best"]) + (n + 1) // 2
        ranked = ceil_bytes(row["base"] if not row["unresolved"] else row["best"])
        for form, lower in (("dense", dense), ("rank", ranked)):
            limit = target - 1 - FIXED - lower
            if limit >= packed_floor:
                job = dict(grid=row["grid"], width=n, form=form,
                           max_packed_bytes=limit)
                if form == "rank":
                    budget = (target - 1 - FIXED - packed_floor) * 8 * SCALE + 1
                    # Reusing a report at a looser target must not lose candidates.
                    job["supports"] = (row["rank_intervals"] if row["budget"] >= budget
                                       else [[1, n]])
                    if not job["supports"]:
                        continue
                yield job


def physical_jobs(records, target, overhead):
    """Use only the two fixed layouts that the executable actually accepts."""
    for row in records:
        n = row["width"]
        dense = ceil_bytes(row["best"]) + (n+1)//2
        # For arbitrary k, max gain per selected key bounds k*largest.
        # Retain all k conservatively if this slope alone is too large.
        sparse = ceil_bytes(row["base"] if row["largest"] <= 24*SCALE else row["best"])
        for form, cost in (("dense", dense), ("sparse", sparse)):
            if overhead + cost < target:
                yield (row["grid"], n, form)


def certificate(records, overhead=None, original=None):
    if [(x["grid"], x["width"]) for x in records] != MENU:
        raise ValueError("menu coverage")
    source = (HERE / "Envelope.lean").read_text()
    src = [source, "namespace QuantEnvelope"]
    base = records[0]["base"]
    names, summaries = [], []
    for row in records:
        if row["base"] != base:
            raise ValueError("open proof obligations")
        terms = ",".join("⟨" + ",".join(map(str, a)) + "⟩" for a in row["proof"])
        n = row["width"]
        name = f'grid{row["grid"]}width{n}'
        summary = name + "cost"
        summaries.append(summary)
        src.append(f"def {summary} : Summary := ⟨{n},{base-row['best']},{row['largest']}⟩")
        src.append(f"theorem {summary}ok : {summary}.check = true := by decide")
        if not row["unresolved"]:
            names.append(name)
            src.append(f"def {name} : Nat × List Band := ({n}, [{terms}])")
            src.append(f"theorem {name}ok : {name}.1 ≤ 131072 ∧ "
                       f"covers {name}.1 1 {name}.2 = true := by decide")
        else:
            for i, band in enumerate(row["proof"]):
                term = ",".join(map(str, band))
                src.append(f"theorem {name}band{i} : Band.valid ⟨{term}⟩ {n} = true := by decide")
            pieces = [(b[0], ".band ⟨" + ",".join(map(str,b)) + "⟩")
                      for b in row["proof"]]
            for k, gain, price, replay in row["points"]:
                flag = "true" if replay else "false"
                pieces.append((k, f".point ⟨{k},{gain},{price},{flag}⟩"))
            if all(hi <= 32 for _, hi in row["unresolved"]):
                terms = ",".join(t for _, t in sorted(pieces))
                src.append(f"theorem {name}rank : rankCover {n} {base} 1 [{terms}] = true := by decide")
        for i, cut in enumerate(row["cuts"]):
            term = ",".join(map(str, cut))
            src.append(f"theorem {name}cut{i} : Cut.valid ⟨{term}⟩ {n} "
                       f"{row['base']} {row['budget']} = true := by decide")
    if overhead is not None:
        src.extend(["def models := [" + ",".join(summaries) + "]",
                    "theorem auditedMinimum :",
                    f"    let valid := fun x => x = {original} ∨ PhysicalAlternatives models {base} {overhead} x",
                    f"    valid {original} ∧ ∀ x, valid x → {original} ≤ x := by",
                    f"  apply physicalPortfolio models {base} {overhead} {original} _ (by decide)",
                    "  unfold models"])
        src.extend(f"  refine List.forall_mem_cons.mpr ⟨{name}ok, ?_⟩" for name in summaries)
        src.append("  simp")
    if overhead is not None and len(names) == len(records):
        src.extend(["def designs := [" + ",".join(names) + "]",
                    "theorem bandMinimum :",
                    f"    let valid := fun x => x = {original} ∨ Alternatives designs {base} {overhead} x",
                    f"    valid {original} ∧ ∀ x, valid x → {original} ≤ x := by",
                    f"  apply portfolio designs {base} {overhead} {original} _ (by decide)",
                    "  unfold designs"])
        src.extend(f"  refine List.forall_mem_cons.mpr ⟨{name}ok, ?_⟩" for name in names)
        src.append("  simp")
    return "\n".join(src + ["end QuantEnvelope", ""])


def run(work, trace, target, packed, audit=False):
    start = r.clock()
    digest = r.sha256(trace.read_bytes()).hexdigest()
    r.check(digest in TEACHERS)
    teacher = TEACHERS[digest]
    r.check(teacher["geo"] + 19102 == FIXED)
    work.mkdir()
    r.reader_inputs(work)
    subprocess.run(["g++", "-O3", "-std=c++17", "-iquote", work,
                    HERE / "envelope.cpp", "-o", work / "scan"], check=True)
    with trace.open("rb") as f:
        data = subprocess.check_output([work / "scan"], stdin=f)
    budget = max(0, (target - 1 - FIXED - packed) * 8 * SCALE + 1)
    records = list(rows(data.splitlines(), budget))
    survivors = [(x["grid"], x["width"], k) for x in records
                 for k, _, _, needs in x["points"] if needs]
    report = dict(trace=digest, teacher=teacher["name"], target=target, packed_floor=packed,
                  fixed=FIXED, jobs=list(jobs(records, target, packed)), rows=records,
                  cost=r.elapsed(start))
    if any(k == 1 for _, _, k in survivors):
        tick = r.clock()
        with trace.open("rb") as f:
            proc = subprocess.run([work / "scan", "--single", str(teacher["main"])],
                                  stdin=f, cwd=work, capture_output=True, check=True)
        r.check(proc.stdout == data)
        trials = [list(map(int, line.split())) for line in proc.stderr.splitlines()]
        report["single"] = dict(trials=trials, cost=r.elapsed(tick))
        if len(trials)==1:
            report["single"]["sha"] = r.sha256((work / "stream").read_bytes()).hexdigest()
    (work / "envelope.json").write_text(json.dumps(report, indent=2))
    if not list(physical_jobs(records, ceil_bytes(records[0]["base"]), 0)):
        (work / "Check.lean").write_text(certificate(records))
    print(len(report["jobs"]), "open designs of", 2 * len(records))
    if audit:
        tick = r.clock()
        sandbox = work / "audit"
        sandbox.mkdir()
        with trace.open("rb") as f:
            proc = subprocess.run([work / "scan", "--audit"], stdin=f, cwd=sandbox,
                                  capture_output=True, check=True)
        r.check(proc.stdout == data)
        # The optional audit writes to stream as well. Preserve the sole
        # survivor for independent inline decoder pricing.
        sizes = []
        for record, line in zip(records, proc.stderr.splitlines(), strict=True):
            grid, n, size, bound = map(int, line.split())
            r.check((grid, n, bound) == (record["grid"], record["width"], record["best"]))
            r.check(ceil_bytes(bound) <= size)
            sizes.append(size)
        report["audit"] = dict(main=sizes, cost=r.elapsed(tick))
        (work / "envelope.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("work", type=Path)
    cli.add_argument("trace", type=Path)
    cli.add_argument("--target", type=int, default=569632)
    cli.add_argument("--packed-floor", type=int, default=0)
    cli.add_argument("--audit", action="store_true")
    cli.add_argument("--fixed", type=Path, nargs=2, metavar=("SEED", "CALGARY"))
    cli.add_argument("--trace-replay", action="store_true",
                     help="use cached forecasts instead of standalone execution with --fixed")
    cli.add_argument("--lean", help="check the generated certificate with this Lean binary")
    args = cli.parse_args()
    if args.trace_replay and not args.fixed:
        cli.error("--trace-replay requires --fixed")
    work = args.work.resolve()
    report = run(work, args.trace, args.target, args.packed_floor, args.audit)
    if args.lean or args.fixed:
        if not (work / "Check.lean").is_file():
            cli.exit(1, "Physical table proof obligations remain. See envelope.json for training jobs.\n")
        subprocess.run([args.lean or "lean", "-DwarningAsError=true", work / "Check.lean"],
                       check=True)
    if args.fixed:
        from .fixed_reader import verify
        seed, corpus = args.fixed
        teacher = TEACHERS[report["trace"]]
        reader = verify(work / "reader-check", seed, corpus, report["rows"], teacher,
                        standalone=not args.trace_replay)
        report["reader"] = reader
        charge = report["fixed"] + reader["packed"] + reader["header"]
        text = certificate(report["rows"], charge, teacher["total"])
        (work / "Portfolio.lean").write_text(text)
        subprocess.run([args.lean or "lean", "-DwarningAsError=true", work / "Portfolio.lean"],
                       check=True)
        (work / "envelope.json").write_text(json.dumps(report, indent=2))
        if args.trace_replay:
            from .replay import replay
            single = work / "stream" if "sha" in report.get("single", {}) else None
            report["replay"] = replay(work / "trace-replay", work / "reader-check",
                                      args.trace, corpus, report, single)
            (work / "envelope.json").write_text(json.dumps(report, indent=2))
        print(reader)
