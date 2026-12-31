"""Pre-training gate for fixed-forecast order proposals."""
import json
from pathlib import Path
import resource
import subprocess
from ..sharing import run as r

HERE = Path(__file__).resolve().parent


def packed_budget(incumbent, fixed, floor):
    """Largest packed byte count giving any room for strict improvement."""
    return incumbent - fixed - floor - 1


def scan(w):
    start = r.clock()
    subprocess.run(['g++', '-O3', '-I', w, HERE/'floor.cpp', '-o', w/'floor'], check=True)
    with (w/'forecast').open('rb') as f:
        entries, mantissa, exponent, floor = map(int, subprocess.check_output(
            [w/'floor'], stdin=f).split())
    r.check(entries == 18014432 and 0 < mantissa <= 2**32)
    r.check(floor == (exponent-32+7)//8)
    row = dict(entries=entries, mantissa=mantissa, exponent=exponent,
               floor=floor, cost=r.elapsed(start), peak_kib=resource.getrusage(-1).ru_maxrss)
    (w/'floor.json').write_text(json.dumps(row, indent=2)+'\n')
    return row
