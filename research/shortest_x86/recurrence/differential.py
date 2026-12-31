"""Compare generated reader code and the fast filter on real teacher inputs."""

import json
from pathlib import Path
import subprocess
import sys

from .search import HERE, BASE, model, r, run_filter
from ..suffix.screen import signals


def check(w, trace):
    t = r.clock()
    signals(trace)
    r.check(r.sha256((w / "forecast").read_bytes()).hexdigest() == BASE["forecast"])
    n = 524288
    src = (HERE.parent / "suffix/probe.cpp").read_text()
    r.check(src.count("n==18022496") == 1 and src.count("if(n<18022496)") == 1)
    src = src.replace("n==18022496", "true").replace("if(n<18022496)", "if(false)")
    (w / "compare.cpp").write_text(src)
    pairs = []
    for row in json.loads((w / "prices.json").read_text())["rows"][2::2]:
        plan = row["plan"]
        reader, trie = model(plan)
        (w / "adaptive_expert.h").write_text(reader)
        (w / "backoff.h").write_text(trie)
        subprocess.run(
            ["g++", "-O3", "-ffp-contract=off", w / "compare.cpp", "-o", w / "compare"],
            check=True,
        )
        actual = subprocess.check_output([w / "compare", trace, str(n)])
        with (w / "expected").open("wb") as f:
            run_filter(w, [plan], n, f)
        r.check(len(actual) == n * 4 and actual == (w / "expected").read_bytes())
        pairs.append(dict(plan=plan, sha=r.sha256(actual).hexdigest()))
    return dict(n=n, rows=pairs, cost=r.elapsed(t))


if __name__ == "__main__":
    print(json.dumps(check(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
