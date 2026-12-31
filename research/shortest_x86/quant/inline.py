"""Price the sole replay survivor by embedding its key and weight in code."""
import json
from pathlib import Path

from ..followers.models import generate
from ..tempering import audit
from ..tempering.build import link
from ..tempering.global_fit import configure
from .envelope import TEACHERS, r


def price(work, seed, screen):
    start = r.clock()
    report = json.loads((screen / "envelope.json").read_text())
    teacher = TEACHERS[report["trace"]]
    # --single leaves the last replayed stream on disk. Refuse stale or
    # ambiguous artifacts. The caller must supply its own trusted scan.
    (trial,) = report["single"]["trials"]
    grid, n, key, weight, _, _, length = trial
    main = (screen / "stream").read_bytes()
    raw = seed.read_bytes()
    r.check(r.sha256(raw).hexdigest() == teacher["sha"])
    r.check(len(main) == length and r.sha256(main).hexdigest() == report["single"]["sha"])
    r.check(all(type(x) is int for x in trial) and n > 0 and not n & (n-1))
    r.check(0 <= key < n <= 131072 and grid in (1,4,16) and -8 <= weight <= 7)
    work.mkdir()
    packet = r.handoff(raw)[-(teacher["geo"] + teacher["main"] + 22826):]
    header = configure(work, audit.read("descent")["winner"],
                       audit.read("pool")["params"], 64)
    (work / "composition.h").write_text(header)
    src, trie = generate(teacher["name"])
    (work / "backoff.h").write_text(trie)
    (work / "main").write_bytes(main)
    template = """if(v>32767)v=32767;
        if (((correctionHistory^(v>>11))&MASK)==KEY) {
            int low=v<16384?v:32767-v;
            v=int(v)+WEIGHT*(low>>7);
        }
        return v;"""
    change = (template.replace("MASK", str(n-1)).replace("KEY", str(key))
              .replace("WEIGHT", str(weight*grid)))
    for old, new in [("return v>32767?32767:v;", change),
                     ("void learn(U y){", "void learn(U y){correctionHistory=2*correctionHistory+y;")]:
        r.check(src.count(old)==1)
        src = src.replace(old, new)
    src = "static unsigned correctionHistory;\n"+src
    rows = []
    for columns in (True, False):
        tick = r.clock()
        blob, row = link(work, packet, columns, src, old_main=teacher["main"])
        r.check(len(blob) == row["total"] and row["main"] == length)
        rows.append(dict(row, cost=r.elapsed(tick)))
        (work / f"inline-{int(columns)}.run").write_bytes(blob)
    result = dict(trial=trial, rows=rows, cost=r.elapsed(start))
    (work / "inline.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    import sys
    print(price(*(Path(x).resolve() for x in sys.argv[1:])))
