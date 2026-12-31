"""Offline audit of packed reader measurements, independent of benchmark inputs."""
import json
import math
import resource
import subprocess
import tempfile
import time
from pathlib import Path

from .cheap import root
from .run import HERE, check, sha256

DATA = HERE / 'packed'
GROUPS = ('cheap', 'fold', 'fields', 'attrs', 'jointcheap')
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
WIN = 'd700bdd7d018bc223e3323792ec796f56ffbbad84590da1457cbb8e3b69d6a1b'
BASE = '9831d494ea0a9c57fde40eab0c8273d3498fd5dfc9cdecb974fda5fcb99cb7c7'


def read(name):
    return json.loads((DATA / (name+'.json')).read_text())


def cpu(cost):
    terms = [cost[k] for k in ('parent','child_user','child_system')]
    check(all(math.isfinite(t) and t >= 0 for t in terms))
    return sum(terms)


def manifest():
    return {name: h for h,name in (line.split() for line in
            (HERE / '../../calgary.sha256').read_text().splitlines())}


def validate_native(record):
    check(record['image'] == WIN and record['bytes'] == 571232)
    check(record['exit'] == record['stderr'] == 0 and record['exact'] is True)
    check(record['size'] == 3141622 and record['output'] == OUTPUT)
    check(record['files'] == manifest() and len(record['files']) == 14)
    check(record['user'] > 0 and record['system'] >= 0 and record['wall'] > 0)


def native(exe, corpus, receipt):
    """Execute only the pinned ELF. Preserve the meter even on a failed run."""
    if receipt.exists():
        raise FileExistsError(receipt)
    exe = exe.resolve()
    blob = exe.read_bytes()
    check(len(blob) == 571232 and sha256(blob).hexdigest() == WIN)
    files = manifest()
    parts = [(corpus/name).read_bytes() for name in files]
    check([sha256(b).hexdigest() for b in parts] == list(files.values()))
    target = b''.join(parts)
    check(sha256(target).hexdigest() == OUTPUT)
    before = resource.getrusage(-1)
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        # Execute exactly the bytes checked above, even if the source changes.
        private = Path(tmp)/'winner'
        private.write_bytes(blob)
        private.chmod(0o700)
        r = subprocess.run([private], cwd=tmp, env={}, stdin=subprocess.DEVNULL,
                           capture_output=True)
    after = resource.getrusage(-1)
    result = dict(image=WIN, bytes=len(blob), exit=r.returncode, stderr=len(r.stderr),
                  output=sha256(r.stdout).hexdigest(), size=len(r.stdout),
                  exact=r.stdout == target, wall=time.monotonic()-start,
                  user=after.ru_utime-before.ru_utime, system=after.ru_stime-before.ru_stime,
                  peak_KiB=after.ru_maxrss)
    if result['exact']:
        result['files'] = files
    with receipt.open('x') as out:
        json.dump(result, out, indent=2)
    validate_native(result)


def audit(groups):
    ref, case, _ = root()
    rows = [row for group in groups for row in group['rows']]
    pairs = [(r['mask'],r['packed']) for r in rows]
    check(len(set(r['mask'] for r in rows)) == len(rows) == 55)
    line = 'def measured : List (Nat × Nat) := ' + str(pairs)
    check(line in (HERE/'Packed.lean').read_text().splitlines())
    check(rows[0]['sha'] == ref['sha'] and rows[0]['inner'] == ref['inner'])
    for r in rows:
        check(r['main'] == 496323 and r['transpose'] is False)
        check(r['total'] == 1080+r['packed']+37781+r['main']+4573+18253-4)
        check(r['small'] == r['total']-1)
        for k in ('sha','inner','digest'):
            check(len(bytes.fromhex(r[k])) == 32)
    selected = min(rows,key=lambda r:r['small'])
    check(selected['mask'] == 20480 and selected['small']-3 == 571232)
    total = sum(cpu(g['cost']) for g in groups)
    for name, image in [('replaycheap',BASE), ('verified20480',WIN)]:
        proof = read(name)
        check(proof['native'] is False and proof['image'] == image)
        check(proof['trace'] == case['trace'] and proof['output'] == OUTPUT)
        check(proof['size'] == 3141622)
        total += cpu(proof['all'])
    return total


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 4:
        native(*(Path(x) for x in sys.argv[1:]))
    else:
        check(len(sys.argv) == 1)
        print(audit([read(name) for name in GROUPS]))
