"""Recompute the rankings, ablations, CPU ledger and finite price witness."""

import math
from .experiment import (
    BASE,
    HERE,
    LEVELS,
    additional,
    choose,
    decisions,
    plans,
    prefix_scores,
    read,
    r,
    score,
    shortlist,
    summarize,
    windows,
)
from ..audit import cpu, certificate as price_table

ROOT = HERE / "evidence"
STAGES = (
    "capture",
    "filters",
    "routes",
    "early",
    "selection",
    "oracle",
    "priced_filters",
    "priced_routes",
    "carry",
    "extra_early",
    "carried_selection",
    "priced_extra",
    "native",
)


def certificate(full):
    return price_table(full).replace("RecurrencePrices", "CalibrationPrices")


def rows(root):
    return sum(
        (
            read(root, "priced_" + name)["rows"]
            for name in ("filters", "routes", "extra")
        ),
        [],
    )


def error(estimates, reference):
    deltas = [abs(a - b) for a, b in zip(estimates, reference, strict=True)]
    return round(sum(deltas) / len(deltas), 4)


def compare(root):
    filters = read(root, "filters")
    ref = read(root, "oracle")["scores"]
    prefix, _ = prefix_scores(filters["words"])
    mean = [summarize(p)[0] for p in filters["estimates"]]
    cautious = [score(p) for p in filters["estimates"]]
    full = rows(root)
    totals = {x["key"]: x["total"] for x in full if x["columns"]}
    packed = read(root, "early")["prices"]
    packed.update(read(root, "extra_early")["prices"])
    actual = [
        x for x in full if x["columns"] and x["key"] != "base" and x["key"] in packed
    ]
    carried = read(root, "carry")["estimates"]
    continued = [summarize(p)[0] for p in carried]
    guarded = [score(p) for p in carried]
    decisions_by_strategy = decisions(root)["picks"]
    checks = {}
    for name, estimates in [
        ("prefix", prefix),
        ("stratified", mean),
        ("cautious", cautious),
        ("carry", continued),
        ("carry_guarded", guarded),
    ]:
        idx = max(range(len(estimates)), key=estimates.__getitem__)
        checks[name] = dict(
            mae=error(estimates, ref),
            positive=sum(x > 0 for x in estimates),
            false_positive=sum(
                x > 0 and y <= 0 for x, y in zip(estimates, ref, strict=True)
            ),
            leader=idx,
            full_gain=ref[idx],
        )
    differences = [x["packed"] - packed[x["key"]] for x in actual]
    return dict(
        filters=checks,
        carry_covered=sum(a <= b for a, b in zip(guarded, ref, strict=True)),
        carry_penalties={
            family: {k: totals[key] - BASE["total"] for k, key in variants.items()}
            for family, variants in decisions(root, True)["picks"].items()
        },
        covered=sum(a <= b for a, b in zip(cautious, ref, strict=True)),
        best_full=max(ref),
        best_full_index=ref.index(max(ref)),
        packed_mae=sum(map(abs, differences)) / len(differences),
        packed_max=max(map(abs, differences)),
        penalties={
            family: {k: totals[key] - BASE["total"] for k, key in variants.items()}
            for family, variants in decisions_by_strategy.items()
        },
    )


def verify(root=ROOT):
    cap = read(root, "capture")
    r.check(cap["forecast"] == BASE["forecast"] and cap["levels"] == LEVELS)
    data = read(root, "filters")
    lengths = data["lengths"]
    r.check(len(lengths) == 12 and sum(lengths) == r.N)
    spans = list(windows(lengths))
    r.check(len(spans) == 48 and sum(w[1] for w in spans) == 524160)
    r.check(all(a[0] + a[1] <= b[0] - b[2] for a, b in zip(spans, spans[1:])))
    words = data["words"]
    r.check(words == read(HERE.parent / "evidence", "filters/screen")["learned"])
    menu = list(plans(words))
    ref = read(root, "oracle")["scores"]
    r.check(len(ref) == len(data["estimates"]) == len(menu) == 432)
    r.check(all(math.isfinite(x) for x in ref))
    r.check(len(read(root, "routes")["estimates"]) == 10)
    prior = read(HERE.parent / "evidence", "filters/screen")["rounds"][1]["ranked"]
    for gain, plan in prior:
        r.check(ref[menu.index(tuple(plan))] == gain)
    r.check(len(read(root, "carry")["estimates"]) == len(menu))
    for carry, name in [(False, "selection"), (True, "carried_selection")]:
        frozen = read(root, name)
        for k, v in decisions(root, carry).items():
            r.check(frozen[k] == v)
    keys = (
        ["base"]
        + ["f" + str(i) for i in shortlist(data)]
        + ["m" + str(i) for i in range(10)]
    )
    keys.extend("f" + str(i) for i in additional(root, True))
    full = rows(root)
    r.check(
        [(x["key"], x["columns"]) for x in full]
        == [(k, c) for k in keys for c in (True, False)]
    )
    for x in full:
        r.check(x["geo"] == 42267 and x["main"] > 0 and x["packed"] > 0)
        r.check(
            x["total"] == x["main"] + x["packed"] + 61369
            and len(bytes.fromhex(x["sha"])) == 32
        )
    for a, b in zip(full[::2], full[1::2], strict=True):
        r.check(
            a["main"] == b["main"]
            and sum(g["coded"] for g in a["groups"]) == r.N - 8064
        )
    r.check(full[0]["sha"] == BASE["sha"] and full[0]["total"] == BASE["total"])
    old = read(HERE.parent / "evidence", "routes/prices")["rows"]
    for key, prior_pair in [("m7", old[:2]), ("m2", old[2:])]:
        r.check(
            [x["sha"] for x in full if x["key"] == key]
            == [x["sha"] for x in prior_pair]
        )
    winner = full[choose(full)]
    native = read(root, "native")
    r.check(
        native["sha"] == winner["sha"]
        and native["status"] == native["stderr_bytes"] == 0
    )
    r.check(
        native["exact"] is True and native["size"] == 3141622 and native["files"] == 14
    )
    r.check(native["output"] == read(HERE.parent / "evidence", "native")["output"])
    r.check((HERE / "Prices.lean").read_text() == certificate(full))
    costs = {s: cpu(read(root, s)) for s in STAGES}
    repeat = read(root, "repeat")
    r.check(
        repeat["first"]["pick"] == read(root, "selection")["picks"]["both"]["combined"]
    )
    r.check(repeat["second"]["pick"] == frozen["picks"]["both"]["combined"])
    return dict(
        cached_repeat_cpu=cpu(repeat["first"]) + cpu(repeat["second"]),
        minimum=winner["total"],
        count=len(full),
        selected=frozen["picks"]["both"]["combined"],
        cpu=sum(costs.values()),
        including_repeat=sum(costs.values())+cpu(repeat["first"])+cpu(repeat["second"]),
        costs=costs,
        comparison=compare(root),
    )
