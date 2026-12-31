"""Compare screens on the PR 128 residual grammar. Positive scores are savings."""

import json
import math
from pathlib import Path
import resource
import shutil
import subprocess
from ..search import BASE, r, plans, infer, model, choose
from ..routing import source
from ...suffix.screen import signals

HERE = Path(__file__).resolve().parent
FULL = f"0 {r.N} 0 0 0\n".encode()
KINDS = ("split", "fold", "joint", "wide", "history")


def write(w, name, data, start):
    data.update(cost=r.elapsed(start), peak_child_kib=resource.getrusage(-1).ru_maxrss)
    (w / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")


def compile_mixer(w, word, kind, capture=False):
    src, trie = source(word, kind)
    (w / "adaptive_expert.h").write_text(src)
    (w / "backoff.h").write_text(trie)
    subprocess.run(
        [
            "g++",
            "-O3",
            "-ffp-contract=off",
            "-I",
            w,
            *(["-DCAPTURE"] if capture else []),
            HERE / "mixer.cpp",
            "-o",
            w / "mixer",
        ],
        check=True,
    )


LEVELS = "40ffd7a6b5661ca3a4c991de1c5c0b1e30164e93695263785a96af4bda6ada8d"


def reuse(w, path, cache):
    t = r.clock()
    signals(path)
    for name, pin in [("forecast", BASE["forecast"]), ("levels", LEVELS)]:
        shutil.copyfile(cache / name, w / name)
        r.check(r.sha256((w / name).read_bytes()).hexdigest() == pin)
    write(w, "capture", dict(forecast=BASE["forecast"], levels=LEVELS, reused=True), t)


def capture(w, path):
    t = r.clock()
    signals(path)
    compile_mixer(w, [], "base", True)
    with (w / "forecast").open("wb") as f:
        subprocess.run(
            [w / "mixer", path, w / "levels"], input=FULL, stdout=f, check=True
        )
    digest = r.sha256((w / "forecast").read_bytes()).hexdigest()
    r.check(digest == BASE["forecast"])
    r.check(r.sha256((w / "levels").read_bytes()).hexdigest() == LEVELS)
    write(w, "capture", dict(forecast=digest, levels=LEVELS), t)


def windows(lengths):
    """One disjoint aligned window per quarter, with a local causal warmup."""
    offset = 0
    for file, length in enumerate(lengths):
        r.check(length % 8 == 0 and length >= 4 * 8)
        for panel in range(4):
            lo = offset + 8 * (length * panel // 32)
            hi = offset + 8 * (length * (panel + 1) // 32)
            n = min(10920, hi - lo)
            start = lo + 8 * ((hi - lo - n) // 16)
            yield start, n, min(8192, start - lo), panel, file
        offset += length


def spec(rows):
    return "".join(" ".join(map(str, row)) + "\n" for row in rows).encode()


def panels(losses, lengths):
    sums = [0.0] * 4
    for score, (_, n, _, panel, file) in zip(losses, windows(lengths), strict=True):
        sums[panel] += score * lengths[file] / (8 * n)
    return [round(x, 8) for x in sums]


def summarize(values):
    # The maximum absolute deviation measures sensitivity, without coverage claims.
    r.check(len(values) == 4 and all(math.isfinite(x) for x in values))
    scaled = [round(x * 100000000) for x in values]
    total = sum(scaled)
    return total / 400000000, max(abs(4 * x - total) for x in scaled) / 400000000


def score(values, cost=0):
    mean, radius = summarize(values)
    return mean - radius - cost


def select(rows):
    def net(i):
        if i is None:
            return 0
        values, cost = rows[i]
        mean, radius = summarize(values)
        return round(mean * 400000000) - round(radius * 400000000) - cost * 400000000

    return max([None, *range(len(rows))], key=net)


def lengths_of(path):
    raw = path.read_bytes()
    r.check(r.sha256(raw).hexdigest() == BASE["forecast"])
    labels = raw[2::4]
    lengths = [labels.count(i) for i in range(12)]
    r.check(labels == b"".join(bytes([i]) * n for i, n in enumerate(lengths)))
    return lengths


def filters(w, path):
    t = r.clock()
    lengths = lengths_of(path)
    words = infer(path)
    menu = list(plans(words))
    (w / "windows").write_bytes(spec(windows(lengths)))
    for name, src in [
        ("sample", HERE / "sample.cpp"),
        ("filter", HERE.parent / "screen.cpp"),
    ]:
        subprocess.run(
            ["g++", "-O3", "-ffp-contract=off", src, "-o", w / name], check=True
        )
    raw = subprocess.check_output([w / "sample", path, w / "windows"], input=spec(menu))
    estimates = [panels(map(float, line.split()), lengths) for line in raw.splitlines()]
    r.check(len(estimates) == len(menu))
    write(w, "filters", dict(lengths=lengths, words=words, estimates=estimates), t)


def oracle(w, path):
    t = r.clock()
    menu = list(plans(infer(path)))
    raw = subprocess.check_output([w / "filter", path, str(r.N)], input=spec(menu))
    scores = list(map(float, raw.split()))
    r.check(len(scores) == len(menu))
    write(w, "oracle", dict(scores=scores), t)


def read(w, name):
    return json.loads((w / (name + ".json")).read_text())


def route_menu(words):
    return [(word, k) for word in words for k in KINDS]


def routes(w, path):
    t = r.clock()
    data = read(w, "filters")
    inputs = spec(windows(data["lengths"]))
    scores = []
    for word, kind in [([], "base"), *route_menu(data["words"])]:
        compile_mixer(w, word, kind)
        raw = subprocess.check_output([w / "mixer", path, w / "levels"], input=inputs)
        loss = list(map(float, raw.split()))
        if kind == "base":
            baseline = loss
        else:
            scores.append(
                panels(
                    (a - b for a, b in zip(baseline, loss, strict=True)),
                    data["lengths"],
                )
            )
    write(w, "routes", dict(estimates=scores), t)


def prefix_scores(words):
    """Use previously measured PR 128 prefix losses, without rescoring."""
    ev = HERE.parent / "evidence"
    rows = read(ev, "filters/screen")["rounds"][0]["ranked"]
    table = {tuple(p): s for s, p in rows}
    scale = r.N / 524288
    f = [table[p] * scale for p in plans(words)]
    old = read(ev, "routes/routing")["rows"]
    r.check([(x["word"], x["kind"]) for x in old[1:]] == route_menu(words))
    return f, [(old[0]["bits"] - x["bits"]) * scale / 8 for x in old[1:]]


def top(values, n):
    return sorted(range(len(values)), key=lambda i: -values[i])[:n]


def shortlist(data):
    est = data["estimates"]
    prefix, _ = prefix_scores(data["words"])
    return sorted(
        set(
            top(prefix, 3)
            + top([summarize(x)[0] for x in est], 3)
            + top([score(x) for x in est], 3)
        )
    )


def setup(w, incumbent):
    from ...tempering import audit
    from ...tempering.global_fit import configure

    w.mkdir()
    blob = incumbent.read_bytes()
    r.check(r.sha256(blob).hexdigest() == BASE["sha"])
    packet = r.handoff(blob)[-(BASE["geo"] + BASE["main"] + 22826) :]
    header = configure(
        w, audit.read("descent")["winner"], audit.read("pool")["params"], 64
    )
    (w / "composition.h").write_text(header)
    (w / "side").write_bytes(packet[-22826:-18253])
    (w / "main").write_bytes(packet[BASE["geo"] : -22826])
    return packet


def early(root, incumbent, extra=None):
    from ...tempering.build import estimate_packed

    t = r.clock()
    name = "early" if extra is None else "extra_early"
    w = root / name
    packet = setup(w, incumbent)
    data = read(root, "filters")
    menu = list(plans(data["words"]))
    routes = route_menu(data["words"])
    prices = {}
    if extra is None:
        recipes = (
            [("base", model(None))]
            + [("f" + str(i), model(menu[i])) for i in shortlist(data)]
            + [("m" + str(i), source(*p)) for i, p in enumerate(routes)]
        )
    else:
        recipes = [("f" + str(i), model(menu[i])) for i in extra]
    for key, recipe in recipes:
        src, trie = recipe
        (w / "backoff.h").write_text(trie)
        prices[key] = estimate_packed(w, packet, True, src, BASE["main"])
        print(key, prices[key], flush=True)
    if extra is None:
        r.check(prices["base"] == BASE["packed"])
    write(root, name, dict(prices=prices), t)


def price(root, incumbent, path, out, family, only=None, extra=None):
    """Recode each finalist with aligned original outcomes, then link both layouts."""
    from ...tempering.build import link

    t = r.clock()
    packet = setup(out, incumbent)
    data = read(root, "filters")
    words = data["words"]
    menu = list(plans(words))
    if family == "filters":
        jobs = [("base", None)] + [("f" + str(i), menu[i]) for i in shortlist(data)]
    elif family == "routes":
        jobs = [("m" + str(i), p) for i, p in enumerate(route_menu(words))]
    else:
        r.check(family == "extra" and extra is not None)
        jobs = [("f" + str(i), menu[i]) for i in extra]
    if only is not None:
        jobs = [job for job in jobs if job[0] in ("base", only)]
        r.check(bool(jobs))
    subprocess.run(
        ["g++", "-O3", "-I", out, r.X / "precision/trace.cpp", "-o", out / "trace"],
        check=True,
    )
    rows = []
    for key, p in jobs:
        start = r.clock()
        forecast = out / "predictions"
        if family != "routes":
            src, trie = model(p)
            (out / "backoff.h").write_text(trie)
            if p is None:
                forecast = root / "forecast"
            else:
                with forecast.open("wb") as f:
                    subprocess.run(
                        [root / "filter", root / "forecast", str(r.N), "emit"],
                        input=spec([p]),
                        stdout=f,
                        check=True,
                    )
        else:
            compile_mixer(out, *p)
            src = (out / "adaptive_expert.h").read_text()
            with forecast.open("wb") as f:
                subprocess.run(
                    [out / "mixer", path, root / "levels"],
                    input=FULL,
                    stdout=f,
                    check=True,
                )
        with forecast.open("rb") as f:
            stats = json.loads(
                subprocess.check_output([out / "trace", "0", "8"], cwd=out, stdin=f)
            )
        stream = r.elapsed(start)
        for columns in (True, False):
            tick = r.clock()
            elf, row = link(out, packet, columns, src, old_main=BASE["main"])
            if key == "base" and columns:
                r.check(elf == incumbent.read_bytes())
            row.update(key=key, link=r.elapsed(tick))
            if columns:
                row.update(stream=stream, groups=stats)
            rows.append(row)
            if choose(rows) == len(rows) - 1:
                (out / "winner.run").write_bytes(elf)
            print(key, columns, row["main"], row["packed"], row["total"], flush=True)
        write(root, "priced_" + family, dict(rows=rows), t)
    return rows[choose(rows)]


def decisions(root, carry=False):
    """Freeze the choice without consulting full-trace scores or exact prices."""
    data = read(root, "filters")
    filters = data["estimates"]
    mixers = read(root, "routes")["estimates"]
    fp, mp = prefix_scores(data["words"])
    prices = read(root, "early")["prices"]
    keys = ["f" + str(i) for i in shortlist(data)] + [
        "m" + str(i) for i in range(len(mixers))
    ]
    if carry:
        filters = read(root, "carry")["estimates"]
        keys.extend("f" + str(i) for i in additional(root))
        prices.update(read(root, "extra_early")["prices"])
    r.check(set(prices) == {"base", *keys} and prices["base"] == BASE["packed"])
    rows = {}
    for key in keys:
        i = int(key[1:])
        prefix, values = (
            (fp[i], filters[i]) if key.startswith("f") else (mp[i], mixers[i])
        )
        cost = prices[key] - prices["base"]
        mean, radius = summarize(values)
        rows[key] = dict(
            prefix=prefix,
            stratified=mean,
            cautious=mean - radius,
            prefix_cost=prefix - cost,
            stratified_cost=mean - cost,
            combined=score(values, cost),
        )
    picks = {}
    for family in ("f", "m", "both"):
        options = [key for key in keys if family == "both" or key.startswith(family)]
        picks[family] = {}
        for strategy in rows[options[0]]:
            best = max(options, key=lambda k: rows[k][strategy])
            picks[family][strategy] = best if rows[best][strategy] > 0 else "base"
    # A tie with the incumbent must leave it selected.
    selected = select(
        [
            (
                filters[int(k[1:])] if k[0] == "f" else mixers[int(k[1:])],
                prices[k] - prices["base"],
            )
            for k in keys
        ]
    )
    picks["both"]["combined"] = "base" if selected is None else keys[selected]
    return dict(scores=rows, picks=picks)


def freeze(root, carry=False):
    t = r.clock()
    result = decisions(root, carry)
    write(root, "carried_selection" if carry else "selection", result, t)
    return result["picks"]["both"]["combined"]


def prescreen(root, incumbent, path, cache=None):
    """Measure only the prospective ranking, without full-trace selection."""
    t = r.clock()
    root.mkdir()
    r.check(r.sha256(incumbent.read_bytes()).hexdigest() == BASE["sha"])
    if cache is None:
        capture(root, path)
    else:
        reuse(root, path, cache)
    filters(root, root / "forecast")
    routes(root, path)
    early(root, incumbent)
    freeze(root)
    carried(root)
    early(root, incumbent, additional(root))
    pick = freeze(root, True)
    summary = dict(pick=pick)
    write(root, "prescreen", summary, t)
    return summary


def run(root, incumbent, path, corpus, bench, cache=None):
    """Screen selects a single finalist. Bench prices the comparison set as well."""
    from ..runner import native

    t = r.clock()
    pick = prescreen(root, incumbent, path, cache)["pick"]
    only = None if bench else pick
    # The evaluation pass cannot influence the order or the screen decision.
    if bench:
        oracle(root, root / "forecast")
    results = []
    extra = additional(root, hindsight=bench)
    for family in ["filters", "routes", "extra"]:
        if family == "extra" and (
            not extra or (only and only not in {"f" + str(i) for i in extra})
        ):
            continue
        if family == "routes" and only is not None and not only.startswith("m"):
            continue
        folder = root / family
        best = price(root, incumbent, path, folder, family, only, extra)
        results.append((best, folder))
    winner, folder = min(results, key=lambda pair: pair[0]["total"])
    exe = root / "winner.run"
    exe.write_bytes((folder / "winner.run").read_bytes())
    exe.chmod(0o700)
    report = native(exe, winner, corpus)
    (root / "native.json").write_text(json.dumps(report, indent=2) + "\n")
    if bench:
        from .audit import rows, certificate

        (root / "Prices.lean").write_text(certificate(rows(root)))
    return dict(pick=pick, winner=winner, native=report, cost=r.elapsed(t))


def carried(w):
    """Keep learned corrections between windows. Warmup overwrites short histories."""
    t = r.clock()
    data = read(w, "filters")
    menu = list(plans(data["words"]))
    subprocess.run(
        ["g++", "-O3", "-ffp-contract=off", HERE / "sample.cpp", "-o", w / "carry"],
        check=True,
    )
    raw = subprocess.check_output(
        [w / "carry", w / "forecast", w / "windows", "carry"], input=spec(menu)
    )
    values = [
        panels(map(float, line.split()), data["lengths"]) for line in raw.splitlines()
    ]
    r.check(len(values) == len(menu))
    write(w, "carry", dict(estimates=values), t)


def additional(root, hindsight=False):
    data = read(root, "filters")
    carry = dict(read(root, "carry"), words=data["words"])
    extra = sorted(set(shortlist(carry)) - set(shortlist(data)))
    if hindsight:
        # A separate diagnostic. Never used to decide what to advance.
        best = top(read(root, "oracle")["scores"], 1)[0]
        if best not in extra + shortlist(data):
            extra.append(best)
    return extra
