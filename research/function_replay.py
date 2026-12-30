"""Validate the winning search program and every retained OCM1 schedule."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile

from calgary_outcomes import table
from optimization.abstraction import recover, require
from optimization.bench_layout import meter, elapsed
from optimization.insufficiency import files
from optimization.functions import verify
from minarc import digest


def audit(folder, work):
    entries = files(folder)
    directory = table(entries)
    raw = b"".join(data for _, data in entries)
    report = json.loads((work/"search.json").read_text())
    require(raw == (work/"input").read_bytes() and digest(work/"input") == report["sha256"],
            "wrong benchmark input")
    report.update(directory=len(directory), input_bytes=len(raw), replays={})
    winner = (work/"winner").read_bytes()
    start = meter()
    with tempfile.TemporaryDirectory(dir=work) as td:
        result, _ = verify(raw, winner, report, Path(td).resolve())
    (work/"functions").write_bytes(result)
    report["verify"] = elapsed(start)
    (work/"checked.json").write_text(json.dumps(report, indent=2))
    for row in report["menu"]:
        if row["route"] == "literal":
            continue
        schedule = report["schedules"][row["route"]]
        require(row["total"] == row["header"]+schedule["function_bytes"]+
                schedule["index_bytes"]+row["payload"], "pricing mismatch")
        if row["codec"] != "OCM1":
            continue
        route = row["route"]
        wire = (work/route).read_bytes()
        archive = b"MAB1"+hashlib.sha256(raw).digest()+wire
        require(len(archive) == row["total"], "archive mismatch")
        with tempfile.TemporaryDirectory(dir=work) as td:
            root = Path(td).resolve()
            src, out = root/"program", root/"restored"
            src.write_bytes(archive)
            start = meter()
            recover(src, out, root)
            timing = elapsed(start)
            data = out.read_bytes()
            require(data == raw, "bad concatenation")
            pos = 0
            for name, original in entries:
                require(data[pos:pos+len(original)] == original, name)
                pos += len(original)
            report["replays"][route] = dict(total=len(directory)+len(archive),
                sha256=hashlib.sha256(directory+archive).hexdigest(),
                files=len(entries), decode=timing)
            (work/"replays.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
