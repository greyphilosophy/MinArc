"""Replay the cached Calgary mode-8 event group. Requires NumPy for analysis only."""
import hashlib
import json
from pathlib import Path
import resource
import sys
import time

if not __debug__:
    raise SystemExit("Run with assertions enabled")
start = time.perf_counter()
import numpy as np
from optimization import controller

raw = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
# Exclude the two specialized spans from this specific cached main group.
group = raw[:1490944]+raw[1593344:2373632]+raw[2887496:]
trace = Path(sys.argv[2])
events = np.memmap(trace, dtype='<u4', mode='r')
assert len(events)==8*len(group)
bits = 0.
for i in range(0,len(events),1<<19):
    block = events[i:i+(1<<19)]
    labels = (block>>31).astype('u1')
    assert np.packbits(labels).tobytes()==group[i//8:(i+len(block))//8]
    q = block & 65535
    bits -= np.log2(np.where(labels,q,65536-q)/65536).sum()
price = int(np.ceil(bits/8))
estimate, probes = controller.predict(group)
# This comparison is diagnostic. Fractional forecast loss is no archive bound.
print(json.dumps(dict(events=len(events), group_bytes=len(group), label_match=True,
    trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),
    forecast_bits=float(bits), estimated_V_bytes=estimate, projected_gain=price-estimate,
    probes=len(probes), cpu_s=time.process_time(), wall_s=time.perf_counter()-start,
    peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
