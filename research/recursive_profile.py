"""Profile page search alone and identify duplicate schedules skipped in pricing."""
from pathlib import Path
import json
import sys

from optimization.abstraction import require
from optimization.bench_layout import meter, elapsed
from optimization.functions import explore, schedule, PAGE
from minarc import digest


def profile(work):
    import numpy as np
    report = json.loads((work/"search.json").read_text())
    require(digest(work/"input") == report["sha256"], "different input")
    raw = (work/"input").read_bytes()
    pages = [raw[i:i+PAGE] for i in range(0, len(raw), PAGE)]
    depth = report["depth"]
    t = meter()
    traces = [explore(np, page, depth) for page in pages]
    timing = elapsed(t)
    require(sum(trace[-1][-1] for trace in traces) == report["functions_searched"],
            "proposal count changed")
    books = {}
    for name, plan in report["schedules"].items():
        wire = (work/name).read_bytes()
        books[wire[9:10+plan["function_bytes"]+plan["index_bytes"]]] = name
    rows = []
    for d in range(1, depth+1):
        fits = [trace[d-1] for trace in traces]
        book, _, summary = schedule(pages, fits, 0)
        strong, _, _ = schedule(pages, fits, 128)
        rows.append(dict(depth=d, candidates=sum(f[-1] for f in fits),
                         max_page_depth=max(len(f[1])//5 for f in fits),
                         changed=summary["changed"], same_book_as=books.get(book),
                         conservative_book=books.get(strong)))
    return dict(search_only=timing, depths=rows)


if __name__ == "__main__":
    print(json.dumps(profile(Path(sys.argv[1])), indent=2))
