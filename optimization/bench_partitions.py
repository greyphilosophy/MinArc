"""Run with python -m optimization.bench_partitions CALGARY_DIRECTORY."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

from . import segments as s


def predictor(raw):
    return s._group(raw, True)


def run(root):
    names = 'bib book1 book2 geo news obj1 obj2 paper1 paper2 pic progc progl progp trans'
    data = b''.join((root/name).read_bytes() for name in names.split())
    rows = []
    begin = time.monotonic()
    for start in range(0, len(data), s.LIMIT):
        raw = data[start:start+s.LIMIT]
        row = dict(start=start)
        packets = []
        for fn in (s.encode, s._recursive, s._group, predictor):
            t = time.process_time()
            packet = fn(raw)
            row[fn.__name__+'_cpu'] = time.process_time()-t
            packets.append(packet)
        old, tree, group, pred = packets
        for label, options in [('base', [old]), ('recursive', [old, tree]),
                               ('grouped', [old, group]), ('combined', packets[:3]),
                               ('predictor_only', [old, pred]), ('extended', packets)]:
            winner = min(filter(None, options), key=len)
            row[label] = len(winner)
            t = time.process_time()
            if s.decode(winner, len(raw)) != raw:
                raise ValueError(start)
            row[label+'_decode_cpu'] = time.process_time()-t
        rows.append(row)
    return dict(size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                totals={k: sum(r[k] for r in rows) for k in rows[0] if k != 'start'},
                wall=time.monotonic()-begin, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                pages=rows)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
