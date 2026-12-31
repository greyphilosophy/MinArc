"""Recheck cached Calgary paths and compare loader representations."""
import json
import resource
from struct import unpack_from
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .search import build, check, masks, reader, search, sha256, solve


def clock():
    u = resource.getrusage(-1)
    return time.monotonic(), time.process_time(), u.ru_utime, u.ru_stime


def elapsed(t):
    return dict(zip(('wall', 'parent', 'child_user', 'child_system'),
                    [b-a for a, b in zip(t, clock())]))


def bench(control, cache, directory):
    t = clock()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'classes'))
    import intermediate as ir
    directory.mkdir()
    blob = control.read_bytes()
    words = masks(blob)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        subprocess.run(['g++', '-O3', '-std=c++17', ir.HERE / 'intermediate.cpp',
                        '-o', root / 'events'], check=True)
        traces = {}
        events = None
        for case in ir.inputs():
            name = case['name']
            raw = (cache / (name + '.run')).read_bytes()
            check(ir.digest(raw) == case['sha'])
            # The earlier readers terminate each big-endian mask with 66.
            start = unpack_from('<I', raw, 234)[0] - 0x400000
            fields = raw[start:start+104].split(b'B')
            check(fields[-1] == b'' and
                  tuple(int.from_bytes(x, 'big') for x in fields[:-1]) == words)
            inner = ir.handoff(raw)
            check(ir.digest(inner) == case['inner'])
            key, record = ir.recover(cache, root, case, inner)
            check(events is None or events == key[0])
            events = key[0]
            traces[name] = record
    report = dict(screen=elapsed(t), traces=traces, decisions=ir.EVENTS)
    t = clock()
    winner, plan, rows = search(blob)
    check(len(rows) == 2304)
    valid = [row for row in rows if row[-1] <= 107]
    price = lambda row: sum(row[-2:]) + len(blob) - 113
    check(min(valid, key=price) == plan and price(plan) == len(winner))
    report.update(search=elapsed(t), count=len(rows), admitted=len(valid),
                  ledger=sha256(json.dumps(rows).encode()).hexdigest(),
                  fixed=len(blob)-113, control=len(blob), winner=plan,
                  size=len(winner), image=ir.digest(winner))
    t = clock()
    original = ir.handoff(blob)
    check(ir.handoff(winner) == original)
    # Exercise both rank modes and both code generation paths natively.
    for binary in (True, False):
        for signed in (True, False):
            row = min((r for r in valid if (r[0] == 256) == binary and r[3] == signed),
                      key=price)
            key = row[:4]
            image = build(blob, reader(*key), solve(words, *key))
            check(len(image) == price(row) and ir.handoff(image) == original)
            report.setdefault('controls', []).append(row)
    report.update(inner=ir.digest(original), handoff=elapsed(t),
                  peak_child_KiB=resource.getrusage(-1).ru_maxrss)
    path = directory / 'winner.run'
    path.write_bytes(winner)
    path.chmod(0o700)
    (directory / 'ledger.json').write_text(json.dumps(rows))
    (directory / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))
