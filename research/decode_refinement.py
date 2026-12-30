"""Time a fresh CLI decoder on one actual archive in an isolated process."""
from pathlib import Path
import json
import resource
import subprocess
import sys
import time


def usage():
    return sum(r.ru_utime+r.ru_stime for r in
               (resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN)))


def decode(root, wire, out):
    start,wall=usage(),time.monotonic()
    receipt=json.loads(subprocess.check_output(
        [sys.executable,root/'minarc.py','decompress',wire,out,'-j1']))
    return dict(cpu=round(usage()-start,6),wall=round(time.monotonic()-wall,6),
                peak_kib=receipt['peak_process_KiB'],sha256=receipt['output_sha256'])


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    src,dest=map(Path,sys.argv[1:])
    dest.mkdir()
    (dest/'wire').write_bytes(src.read_bytes())
    result=decode(root,dest/'wire',dest/'out')
    (dest/'receipt').write_text(json.dumps(result))
    (dest/'receipt').rename(dest/'done')
