"""Run after building the two trusted local tools. Emit aggregate receipts only."""
import csv
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

REFERENCE = 'f9f20def52f6ac31d281036c15f5274f259906febdaac1f1ce594f06d7154c03'
HERE = Path(__file__).resolve().parent


def run(args, cwd):
    start = time.monotonic()
    proc = subprocess.Popen(args, cwd=cwd, env={})
    _, status, usage = os.wait4(proc.pid, 0)
    proc.returncode = os.waitstatus_to_exitcode(status)
    if proc.returncode:
        raise RuntimeError(args)
    return (round(time.monotonic()-start, 5), round(usage.ru_utime+usage.ru_stime, 5),
            usage.ru_maxrss)


def main(src):
    original = src.read_bytes()
    if hashlib.sha256(original).hexdigest() != REFERENCE:
        raise ValueError('unexpected rank trace')
    reader = (HERE/'dec').stat().st_size
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('id hot warm cold packet reader total state enc_wall enc_cpu enc_KiB dec_wall dec_cpu dec_KiB sha256'.split())
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for i in range(25):
            folder = root / str(i)
            folder.mkdir()
            e = run([HERE/'enc', src, 'packet', str(i)], folder)
            data = (folder/'packet').read_bytes()
            n, mode, h, w, c = struct.unpack_from('<5I', data)
            if (n, mode, len(data)) != (356941, 0x31525400+i, 62865+h+w+c):
                raise ValueError(i)
            d = run([HERE/'dec', 'packet', 'decoded'], folder)
            if (folder/'decoded').read_bytes() != original:
                raise ValueError(i)
            banks = [3, 2, 2, 2, 1]
            state = banks[i//5]*8192 + banks[i%5]*851968
            writer.writerow([i,h,w,c,len(data),reader,len(data)+reader,state,
                             *e,*d,hashlib.sha256(data).hexdigest()])
            sys.stdout.flush()


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
