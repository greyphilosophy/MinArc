"""Branch and bound over pinned Calgary readers and their loader suffixes."""
import json
import resource
import subprocess
import tempfile
import time
from pathlib import Path

import intermediate as ir
from transform_classes import HERE, digest, handoff, require, rewrite


def conditional():
    return json.loads((HERE / 'conditional.json').read_text())


def exhaustive(folder, temp):
    best, report = ir.search(folder, temp)
    ir.audit(report)
    base = conditional()
    raw = (folder / 'conditional.run').read_bytes()
    require(digest(raw) == base['sha'])
    inner = handoff(raw)
    require(digest(inner) == base['inner'])
    _, record = ir.recover(folder, temp, base, inner)
    require(all(record[k] == report["paths"][-1][k] for k in ("events","side","geo","pic")))
    report['paths'].append(dict(name='conditional', group=1, **record))
    for mask in range(8):
        image = rewrite(raw, mask, 0, bias=10)
        if mask:
            require(handoff(image) == inner)
        else:
            require(image == raw)
        report['rows'].append(['conditional', 1, mask, 0, len(image), digest(image)])
        if len(image) < len(best):
            best = image
    entries = [(r[1], r[4]) for r in report['rows']]
    report['selected'], report['winner'] = ir.reduce_paths(entries)
    return best, report


def measure(search, folder, cal, out):
    start = time.monotonic()
    require(digest(ir.corpus(cal)) == ir.TARGET)
    with tempfile.TemporaryDirectory() as tmp:
        best, report = search(folder, Path(tmp))
    out.write_bytes(best)
    parent = resource.getrusage(0)
    child = resource.getrusage(-1)
    report.update(wall=time.monotonic()-start, parent_cpu=parent.ru_utime+parent.ru_stime,
                  child_user=child.ru_utime, child_system=child.ru_stime,
                  peak_child_kib=child.ru_maxrss, peak_parent_kib=parent.ru_maxrss)
    return report


def frontier(roots, emit):
    """Roots are (class, bytes, optional trim). IDs follow exhaustive order."""
    pending, kept, cuts = [], {}, []
    first = 0
    for i, (group, size, trim) in enumerate(roots):
        credits = ([4] if trim else []) + [1, 1, 1]
        pending.append((size - sum(credits), first, i, credits))
        first += 1 << len(credits)

    def visit(i, start, local, cost, rest):
        group = roots[i][0]
        lower = cost - sum(rest)
        if group in kept and kept[group] <= (lower, start):
            cuts.append([start, 1 << len(rest), lower, kept[group][1]])
            return
        if not rest:
            actual = emit(i, local % 8, 4 * (local // 8), start)
            require(actual == cost)
            kept[group] = (actual, start)
            return
        half = 1 << (len(rest) - 1)
        visit(i, start + half, local + half, cost - rest[0], rest[1:])
        visit(i, start, local, cost, rest[1:])

    for _, start, i, credits in sorted(pending):
        visit(i, start, 0, roots[i][1], credits)
    return sorted(j for _, j in kept.values()), min(kept.values())[1], cuts


def pruned(folder, temp):
    groups, paths, roots, sources = {}, [], [], []
    subprocess.run(['g++', '-std=c++17', '-O3', HERE / 'intermediate.cpp',
                    '-o', temp / 'events'], check=True)
    for base in ir.inputs() + [conditional()]:
        name = base['name']
        raw = (folder / (name + '.run')).read_bytes()
        require(len(raw) == base['size'] and digest(raw) == base['sha'])
        inner = handoff(raw)
        require(digest(inner) == base['inner'])
        key, record = ir.recover(folder, temp, base, inner)
        group = groups.setdefault(key, len(groups))
        paths.append(dict(name=name, group=group, **record))
        roots.append((group, len(raw), not base['zeros']))
        sources.append((raw, inner, 10 if name == 'conditional' else 0))
        if name == 'teacher':
            compact, plan = ir.compact_masks(raw)
            require(digest(compact) == ir.MASK_WINNER and plan['code'] == 28)
            require(handoff(compact) == inner)
            roots.append((group, len(compact), False))
            sources.append((compact, inner, 10))

    leaves, images = [], {}

    def emit(i, mask, trim, index):
        raw, inner, bias = sources[i]
        image = rewrite(raw, mask, trim, bias)
        require(handoff(image) == inner)
        images[index] = image
        leaves.append([index, len(image), digest(image)])
        return len(image)

    selected, winner, cuts = frontier(roots, emit)
    return images[winner], dict(paths=paths, selected=selected, winner=winner,
                                cuts=cuts, leaves=leaves)


WINNER = 'ab7d5d9c859dccf906bbea8feffc439a6ec2524353cefdabc7d8ffd41200e193'


def reference(report):
    """Validate the expanded menu independently of the branch traversal."""
    old = json.loads((HERE / 'intermediate_results.json').read_text())
    ir.audit(old)
    rows = report['rows']
    require(len(rows) == 80 and rows[:72] == old['rows'])
    require(len(report['paths']) == 6 and report['paths'][:5] == old['paths'])
    base = conditional()
    last = report['paths'][-1]
    require(last['name'] == 'conditional' and last['omitted'] == 8064)
    for k in ('events', 'side', 'geo', 'pic', 'group'):
        require(last[k] == old['paths'][-1][k])
    require(last['main'] == '20ac53f8b812029afbbe575ced74f74c2136af56b6e9ec397f854e7f1538e615')
    require(sum(base[k] for k in ('loader','packed','main','side'))
            + 37781 + 18275 - base['zeros'] == base['size'] == 571332)
    for mask, row in enumerate(rows[72:]):
        require(row[:5] == ['conditional', 1, mask, 0, base['size'] - mask.bit_count()])
        require(len(row) == 6 and len(bytes.fromhex(row[-1])) == 32)
    require(rows[72][-1] == base['sha'] and rows[79][-1] == WINNER)
    selected, winner = ir.reduce_paths([(r[1], r[4]) for r in rows])
    require(selected == report['selected'] == [47, 79] and winner == report['winner'] == 79)
    return rows


def audit(report, full=None):
    if full is None:
        full = json.loads((HERE / 'pruning_full.json').read_text())
    rows = reference(full)
    require(report['paths'] == full['paths'])
    require(report['selected'] == full['selected'] and report['winner'] == full['winner'])
    built = set()
    for i, size, sha in report['leaves']:
        require(0 <= i < len(rows) and i not in built and rows[i][4:] == [size, sha])
        built.add(i)
    require(set(report['selected']) <= built)
    covered = built.copy()
    for start, count, lower, witness in report['cuts']:
        require(witness in built and count in (1, 2, 4, 8, 16))
        require(start >= 0 and start % count == 0 and start + count <= len(rows))
        block = rows[start:start+count]
        require(lower == min(r[4] for r in block))
        require((rows[witness][4], witness) <= (lower, start))
        for j, row in enumerate(block, start):
            require(j not in covered and row[0] == block[0][0] and row[1] == rows[witness][1])
            covered.add(j)
    require(len(covered) == len(rows))
    return dict(images=len(rows), built=len(built), pruned=len(rows)-len(built),
                representatives=[rows[i][4] for i in report['selected']],
                minimum=rows[report['winner']][4])


def benchmark(folder, cal, out):
    return measure(pruned, folder, cal, out)


if __name__ == '__main__':
    import sys
    folder, cal, directory = map(Path, sys.argv[1:])
    full = measure(exhaustive, folder, cal, directory / 'full.run')
    require((directory / 'full.run').read_bytes() == (directory / 'winner.run').read_bytes())
    (directory / 'full.json').write_text(json.dumps(full, indent=2))
