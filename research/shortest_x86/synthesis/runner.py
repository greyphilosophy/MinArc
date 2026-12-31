"""Incremental Calgary benchmark. Only the exact pinned winner is executable."""
from pathlib import Path
import json
import resource
import subprocess
import tempfile
import time

from synth.search import check
from .build import sha256, solve, overlap, endpoints
from .side import replay

WINNER = '44f65bd0a6e2e81d684be51736cc1722a83390f3f6a85fc8c7b68c066ad51dd2'
# The 128 widths at byte 22080 of the pinned inner ELF, used only for screening.
WIDTHS = bytes.fromhex('0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a0a070a0f0a0a0a0b0702010a010403090a1a010a0a0a0a0a0c0a0a0706010a020f0a19111017090c12180f0b080f101a160c0f0612181616190a170a0a0a0a0a0a0a0a0b080b0a060a0b06030b06100b0b0b0c0708070b090e0a0a080a0a0a0a0a')


def validate_native(result):
    if (result['image'] != WINNER or result['bytes'] != 571307 or
            result['exit'] != 0 or result['stderr'] != 0 or result['exact'] is not True or
            result['size'] != 3141622 or result['sha'] !=
            '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'):
        raise ValueError('native reconstruction')


def native(image, raw, receipt=None):
    if len(image) != 571307 or sha256(image).hexdigest() != WINNER:
        raise ValueError('winner digest')
    check(raw)
    if receipt is not None and receipt.exists():
        raise FileExistsError(receipt)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d).resolve()/'winner'
        p.write_bytes(image)
        p.chmod(0o700)
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.monotonic()
        r = subprocess.run([p], env={}, cwd=d, stdin=subprocess.DEVNULL,
                           capture_output=True)
        elapsed = time.monotonic()-start
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = dict(image=WINNER, bytes=len(image), exit=r.returncode, stderr=len(r.stderr),
                  size=len(r.stdout), exact=r.stdout == raw, sha=sha256(r.stdout).hexdigest(),
                  wall=elapsed, user=after.ru_utime-before.ru_utime,
                  system=after.ru_stime-before.ru_stime, peak_KiB=after.ru_maxrss)
    if receipt is not None:
        with receipt.open('x') as out:
            json.dump(result, out, indent=2)
    validate_native(result)
    return result


def run(args):
    start, wall = time.process_time(), time.monotonic()
    raw = args.calgary.read_bytes()
    check(raw)
    image, report = solve(args.control.read_bytes())
    if report['sha'] != WINNER:
        raise ValueError('unexpected winner')
    events = args.events.read_bytes()
    report['setup_and_search_cpu'] = time.process_time()-start
    stream = image[-22844:-18271]
    lo, hi = replay(raw,events,WIDTHS,stream)
    if (lo,hi) != (2978887498,3018017661):
        raise ValueError('interval changed')
    report['interval'] = [lo,hi]
    variants = {}
    for n,value in endpoints(lo,hi,image[-18271:]):
        trial = overlap(image,n,value)
        if len(trial) != len(image)+12-n:
            raise ValueError('overlap accounting')
        variants[n] = dict(word=value,size=len(trial),sha=sha256(trial).hexdigest())
    report['overlaps'] = variants
    report['combined_layouts'] = (1+len(variants))*report['layouts']
    args.directory.mkdir()
    (args.directory/'winner.run').write_bytes(image)
    report.update(cpu=time.process_time()-start,wall=time.monotonic()-wall)
    if args.replay:
        report['native'] = native(image,raw,args.directory/'native.json')
        report['total_parent_cpu'] = time.process_time()-start
    return report
