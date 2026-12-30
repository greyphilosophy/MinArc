"""Independently reconstruct and replay raw and zlib offers for every schedule."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import zlib

from optimization.abstraction import require, recover
from optimization.bench_layout import meter, elapsed
from optimization.functions import PAGE
from optimization.insufficiency import files


def transform(chunk, code):
    # Scalar recurrence, independent of the NumPy fitting path.
    for tag, lag, slope, bias in struct.iter_unpack("<BHBB", code):
        dst = bytearray()
        for i, x in enumerate(chunk):
            a = chunk[i-lag] if i >= lag else 0
            b = chunk[i-2*lag] if i >= 2*lag else 0
            p = (slope*a if tag < 2 else 2*a-b if tag < 4 else a ^ (a >> 1))
            p = (p+bias) % 256
            dst.append(x ^ p if tag % 2 else (x-p) % 256)
        chunk = dst
    return chunk


def audit(folder, work):
    entries = files(folder)
    raw = b"".join(x for _, x in entries)
    report = json.loads((work/"search.json").read_text())
    header = b"MAB1"+hashlib.sha256(raw).digest()
    rows = []
    for row in report["menu"]:
        if row.get("codec") == "OCM1":
            continue
        start = meter()
        route = row["route"]
        if route == "literal":
            blob = header+bytes(3)+raw
        else:
            plan = report["schedules"][route]
            end = 10+plan["function_bytes"]+plan["index_bytes"]
            prefix = bytearray((work/route).read_bytes()[:end])
            prefix[4] = int(row["codec"] == "zlib")
            book = [b""]+[bytes.fromhex(d["code"]) for d in plan["programs"]]
            slots = prefix[10+plan["function_bytes"]:] or bytes(report["pages"])
            residual = b"".join(transform(raw[i*PAGE:(i+1)*PAGE], book[idx])
                                for i,idx in enumerate(slots))
            blob = header+prefix+(zlib.compress(residual, 9) if prefix[4] else residual)
        require(len(blob) == row["total"], "price mismatch")
        with tempfile.TemporaryDirectory(dir=work) as td:
            root = Path(td).resolve()
            src, out = root/"archive", root/"raw"
            src.write_bytes(blob)
            rebuild = elapsed(start)
            start = meter()
            recover(src, out, root)
            timing = elapsed(start)
            require(out.read_bytes() == raw, "wrong restored bytes")
        rows.append(dict(route=route, codec=row.get("codec"), total=len(blob),
                         files=len(entries), rebuild=rebuild, decode=timing))
    (work/"controls.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
