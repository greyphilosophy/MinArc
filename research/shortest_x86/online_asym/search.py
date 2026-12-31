"""Learn separate corrections from the decoder's causal sequence."""

import json
import resource
import subprocess
from pathlib import Path

from ..double_base import coded_counts
from ..recurrence.search import BASE, build, model, r
from ..suffix.screen import signals
from .plans import MENU, select

HERE = Path(__file__).resolve().parent


def typename(plan):
    return "OnlineAsym<" + ",".join(str(int(i)) for i in plan) + ">"


def reader(plan):
    src, trie = model(None)
    for key, repl in [
        ("struct Expert {", "struct Expert { " + typename(plan) + " online{};"),
        ("return v>32767?32767:v;", "return online.forecast(v>32767?32767:v);"),
        ("void learn(U y){", "void learn(U y){online.learn(y);"),
    ]:
        r.check(src.count(key) == 1)
        src = src.replace(key, repl)
    return (HERE / "online.h").read_text() + src, trie


def screen(w, cache):
    start = r.clock()
    _, _, _, skip = coded_counts(cache, include_skip=True)
    (w / "skip").write_bytes(bytes(r.N - len(skip)) + skip.tobytes())
    (w / "menu.inc").write_text(
        "".join(f"evaluate<{typename(p)}>({i},selected);\n" for i, p in enumerate(MENU))
    )
    subprocess.run(
        ["g++", "-O3", "-std=c++17", "-I", w, HERE / "screen.cpp", "-o", w / "scan"],
        check=True,
    )
    stdout = subprocess.check_output([w / "scan", cache, w / "skip", "-1"], text=True)
    rows = []
    for i, line in enumerate(stdout.splitlines()):
        k, s, b = line.split()
        r.check(i == int(k))
        rows.append({"plan": MENU[i], "saved_bits": float(s), "state_bytes": int(b)})
    r.check(len(rows) == len(MENU))
    report = {
        "forecast": BASE["forecast"],
        "events": r.N,
        "coded": r.N - int(skip.sum()),
        "rows": rows,
        "selected": select(rows),
        "cost": r.elapsed(start),
    }
    (w / "screen.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def run(w, incumbent, cache, features):
    start = r.clock()
    w.mkdir()
    signals(features)
    report = screen(w, cache)
    print("selected", [(i, report["rows"][i]) for i in report["selected"]], flush=True)
    checks = []
    probe = (r.X / "suffix/probe.cpp").read_text()
    r.check(probe.count("if(n==18022496)") == 1 and probe.count("if(n<18022496)") == 1)
    (w / "probe.cpp").write_text(
        probe.replace("if(n==18022496)", "if(true)").replace(
            "if(n<18022496)", "if(false)"
        )
    )

    def emit(folder, key):
        src, trie = model(None) if key is None else reader(MENU[key])
        (folder / "backoff.h").write_text(trie)
        if key is None:
            (folder / "forecast").write_bytes(cache.read_bytes())
            return src
        with (folder / "forecast").open("wb") as out:
            subprocess.run(
                [w / "scan", cache, w / "skip", str(key)], stdout=out, check=True
            )
        (w / "adaptive_expert.h").write_text(src)
        subprocess.run(
            ["g++", "-O3", "-ffp-contract=off", w / "probe.cpp", "-o", w / "probe"],
            check=True,
        )
        n = 524288
        actual = subprocess.check_output([w / "probe", features, str(n)])
        with (w / "forecast").open("rb") as f:
            r.check(len(actual) == n * 4 and f.read(n * 4) == actual)
        checks.append(
            {
                "plan": key,
                "prefix": r.sha256(actual).hexdigest(),
                "trace": r.sha256((w / "forecast").read_bytes()).hexdigest(),
            }
        )
        return src

    winner = build(w, incumbent, [None, *report["selected"]], custom=emit)
    image = w / "winner.run"
    r.check(r.sha256(image.read_bytes()).hexdigest() == winner["sha"])
    image.chmod(0o700)
    result = {
        "winner": winner,
        "checks": checks,
        "prefix_events": 524288,
        "cost": r.elapsed(start),
        "parent_peak_kib": resource.getrusage(0).ru_maxrss,
        "child_peak_kib": resource.getrusage(-1).ru_maxrss,
    }
    (w / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
