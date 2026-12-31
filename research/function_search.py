"""Measure the complete search and retain OCM1 offers for independent replay."""
from pathlib import Path
import json
import sys

from optimization.functions import search
from optimization.bench_layout import meter, elapsed
from optimization.insufficiency import files
from minarc import digest

if __name__ == "__main__":
    folder, work = map(Path, sys.argv[1:])
    work = work.resolve()
    entries = files(folder)
    raw = b"".join(data for _, data in entries)
    (work/"input").write_bytes(raw)
    start = meter()
    wire, report = search(raw, work, work)
    (work/"winner").write_bytes(wire)
    report["search"] = elapsed(start)
    report["sha256"] = digest(work/"input")
    (work/"search.json").write_text(json.dumps(report, indent=2))
    print(report["menu"])
