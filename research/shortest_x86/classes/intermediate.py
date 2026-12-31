"""Calgary x86-64 optimizer with two levels of observational equivalence."""
import json
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from transform_classes import HERE, digest, handoff, minima, require, rewrite
from verify_native import corpus

sys.path.insert(0, str(HERE.parent))
from context_rank.search import solve as compact_masks, WINNER as MASK_WINNER

EVENTS = 18_022_496
TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def observe(trace, count=EVENTS):
    """File number and recovered bit at every step, dropping forecast weights."""
    require(len(trace) == 4 * count)
    files, bits = trace[2::4], trace[3::4]
    require(max(files, default=0) < 12 and max(bits, default=0) < 2)
    return files, bits


def reduce_paths(entries):
    """Caller supplies complete paths already verified against one target."""
    require(bool(entries))
    representatives = sorted(minima(entries).values())
    winner = min(representatives, key=lambda i: entries[i][1])
    return representatives, winner


def inputs():
    return json.loads((HERE / 'intermediate_inputs.json').read_text())


def split(inner, base):
    m, s = base['main'], base['side']
    length = 37781 + m + s + 18275
    require(len(inner) > length)
    tail = inner[-length:]
    return tail[:37781], tail[37781:37781+m], tail[-18275-s:-18275], tail[-18275:]


def recover(folder, temp, base, inner):
    name = base['name']
    trace = (folder / (name + '.trace')).read_bytes()
    require(digest(trace) == base['trace'])
    geo, main, side, pic = split(inner, base)
    (temp / 'main').write_bytes(main)
    (temp / 'side').write_bytes(side)
    # The C++ pass checks every inferred or decoded bit against the trace.
    skipped = int(subprocess.check_output(
        ['./events', str(int(name != 'width'))], cwd=temp, input=trace))
    require((temp / 'roundtrip').read_bytes() == main)
    events = observe(trace)
    return (events, side, geo, pic), dict(
        omitted=skipped, events=digest(b''.join(events)), main=digest(main),
        side=digest(side), geo=digest(geo), pic=digest(pic))


def search(folder, temp):
    rows, evidence, entries = [], [], []
    groups = {}
    best = None
    subprocess.run(['g++', '-std=c++17', '-O3', HERE / 'intermediate.cpp',
                    '-o', temp / 'events'], check=True)
    for base in inputs():
        name = base['name']
        raw = (folder / (name + '.run')).read_bytes()
        require(len(raw) == base['size'] and digest(raw) == base['sha'])
        inner = handoff(raw)
        require(digest(inner) == base['inner'])
        key, record = recover(folder, temp, base, inner)
        group = groups.setdefault(key, len(groups))
        evidence.append(dict(name=name, group=group, **record))
        for trim in ([0] if base['zeros'] else [0, 4]):
            for mask in range(8):
                image = rewrite(raw, mask, trim)
                if mask or trim:
                    require(handoff(image) == inner)
                else:
                    require(image == raw)
                entries.append((group, len(image)))
                rows.append([name, group, mask, trim, len(image), digest(image)])
                if best is None or len(image) < len(best):
                    best = image
        print(name, group, len(rows), flush=True)
    # The compact mask encoding is another spelling of the teacher's
    # initialization state. Validate each complete handoff independently.
    require(name == 'teacher')
    compact, plan = compact_masks(raw)
    require(digest(compact) == MASK_WINNER and plan['code'] == 28)
    for mask in range(8):
        image = rewrite(compact, mask, 0, bias=plan['code'] - 18)
        require(handoff(image) == inner)
        entries.append((group, len(image)))
        rows.append(['compact', group, mask, 0, len(image), digest(image)])
        if len(image) < len(best):
            best = image
    selected, winner = reduce_paths(entries)
    require(digest(best) == rows[winner][-1])
    return best, dict(rows=rows, paths=evidence, selected=selected, winner=winner)


def benchmark(folder, cal, out):
    start = time.monotonic()
    target = corpus(cal)
    require(digest(target) == TARGET)
    with tempfile.TemporaryDirectory() as tmp:
        best, report = search(folder, Path(tmp))
    # Only complete paths can compete across different continuations.
    u = resource.getrusage(-1)
    report.update(wall=time.monotonic()-start, parent_cpu=time.process_time(),
                  child_user=u.ru_utime, child_system=u.ru_stime,
                  peak_child_kib=u.ru_maxrss, peak_parent_kib=resource.getrusage(0).ru_maxrss)
    audit(report)
    out.write_bytes(best)
    return report


def check_replays():
    replays = json.loads((HERE / 'intermediate_replays.json').read_text())
    require([x['name'] for x in replays] == [b['name'] for b in inputs()])
    for replay, base in zip(replays, inputs()):
        require(replay['output'] == TARGET and replay['inner'] == base['inner']
                and replay['trace'] == base['trace'])


def audit(report):
    """Recheck the measured finite menu, without executing any artifacts."""
    check_replays()
    bases = inputs()
    groups = [0, 0, 0, 1, 1]
    require([b['size'] for b in bases] == [571740, 571670, 571520, 571537, 571350])
    require(len(report['paths']) == len(bases))
    require(len(report['rows']) == 72)
    keys = {}
    prices = []
    for i, (base, record) in enumerate(zip(bases, report['paths'])):
        total = sum(base[k] for k in ('loader', 'packed', 'main', 'side'))
        require(total + 37781 + 18275 - base['zeros'] == base['size'])
        require(record['name'] == base['name'])
        require(record['omitted'] == (0 if i == 0 else 8064))
        require(record['events'] == 'a79fec22851f85a7b25c6b952d18ba72aa66b7d4237f7ee869e1aa1f3c53126f')
        key = tuple(record[k] for k in ('events','side','geo','pic'))
        require(keys.setdefault(key, len(keys)) == record['group'] == groups[i])
        for trim in ([0,4] if i < 3 else [0]):
            for mask in range(8):
                row = report['rows'][len(prices)]
                cost = base['size'] - trim - mask.bit_count()
                require(row[:5] == [base['name'], groups[i], mask, trim, cost])
                require(len(row) == 6 and len(bytes.fromhex(row[5])) == 32)
                if not mask and not trim:
                    require(row[5] == base['sha'])
                prices.append((groups[i],cost))
    require(len({r['main'] for r in report['paths']}) == 5)
    for mask in range(8):
        row = report['rows'][64 + mask]
        cost = bases[-1]['size'] + (28 - 18) + (85 - 104) - mask.bit_count()
        require(row[:5] == ['compact', 1, mask, 0, cost])
        require(len(row) == 6 and len(bytes.fromhex(row[5])) == 32)
        if not mask:
            require(row[5] == MASK_WINNER)
        prices.append((1, cost))
    kept, winner = reduce_paths(prices)
    require(kept == report['selected'] == [47,71])
    require(winner == report['winner'] == 71)
    require(report['rows'][winner][-1] == 'f779da06709b976cfaa068b9f84e912fc7c622319e11b6ac6f212c3ce68ead03')
    return dict(images=len(prices), representatives=[prices[i][1] for i in kept],
                minimum=prices[winner][1])
