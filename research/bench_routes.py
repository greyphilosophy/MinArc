"""Replay every canonical spatial route through General's archive reader."""
import json
from pathlib import Path
import resource
import sys
import tempfile
from bench_spatial import clock, elapsed, digest, frame, m
from optimization import spatial_routes as routes


def compare(src):
    start = clock()
    raw = src.read_bytes()
    rows = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        archive, out = root/'a', root/'out'
        packets = routes.candidates(raw)
        for bits in routes.WIDTHS:
            if len(raw) < 1 << bits:
                break
            for name in routes.menu(bits):
                t = clock()
                packet = next(packets)
                if packet[1] != bits or packet[3:3+packet[2]] != name.encode():
                    raise ValueError('route order')
                wire = frame(raw, packet)
                enc = elapsed(t)
                t = clock()
                if len(packet) <= len(raw)+1:
                    archive.write_bytes(wire)
                    m.recover(archive, out, root, ())
                    restored = out.read_bytes()
                    out.unlink()
                else:
                    restored = routes.decode(packet, len(raw))
                if restored != raw:
                    raise ValueError('route replay mismatch')
                rows.append(dict(bits=bits, route=name, total=len(wire), sha=digest(wire).hex(),
                                 encode=enc, decode=elapsed(t)))
    return dict(sha=digest(raw).hex(), rows=rows, total=elapsed(start),
                peak_kib=resource.getrusage(0).ru_maxrss)


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
