"""Early pruning over linked predictor, raster and mask-transform choices."""
import hashlib
import json
import resource
import subprocess
import tempfile
import time

from pathlib import Path
from struct import pack_into, unpack_from

import intermediate as ir

from transform_classes import HERE, digest, require, handoff


def positional(raw):
    """Recode the 32 initial masks using an unsigned radix and bias 185."""
    require(raw[251:274] == bytes.fromhex('3c4174053c407504f9aceb02d0f8880773e983c708e2e4'))
    digits = bytearray()
    data = iter(raw[1001:1086])
    for d in data:
        if d in (64, 65):
            digits.extend((65 - d, (next(data) + 71) & 255))
        else:
            value = d // 2 - 128 * (d >> 7)
            digit = (value + 71) & 255
            require(0 < digit < 128)
            digits.append(2 * digit + d % 2)
    require(len(digits) == 85)
    image = bytearray(raw)
    # ELF file and memory sizes, digit pointer, packet end and name pointer.
    for offset in (96, 104, 234, 817, 912):
        pack_into('<I', image, offset, unpack_from('<I', raw, offset)[0] - 6)
    image[1001:1086] = digits
    image[251:274] = bytes.fromhex('d0e87501ac8d40b9880773ef83c708e2ea')
    return bytes(image)


WINNER = '369d7d0e55f46a625263dc86ee96acfc5370ddbd4b0822c4dfcf30586a5209c1'
PIC = (18253, 18275)
CACHE = {
    'signals': 'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b',
    'levels': '38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a',
}


def inputs():
    manifest = (HERE / 'branches.json').read_bytes()
    require(digest(manifest) == '2d94109fd195715a84310155cee7c028721391723b275522b3a383d2d244be12')
    return json.loads(manifest)


def prepare(folder, cal, tmp):
    require(digest(ir.corpus(cal)) == ir.TARGET)
    for name, expected in CACHE.items():
        with (folder / name).open('rb') as f:
            require(hashlib.file_digest(f, 'sha256').hexdigest() == expected)
    subprocess.run(['g++', '-std=c++17', '-O3', HERE / 'intermediate.cpp',
                    '-o', tmp / 'events'], check=True)


def replay(folder, tmp, row):
    model = (folder / f"{row['id']}.h").read_bytes()
    require(digest(model) == row['model'])
    (tmp / 'model.h').write_bytes(model)
    subprocess.run(['g++', '-std=c++17', '-O3', '-ffp-contract=off', '-DTRACE_ONLY', '-I', tmp,
                    HERE.parent / 'conditional/emit.cpp', '-o', tmp / 'predict'], check=True)
    with (tmp / 'trace').open('wb') as f:
        subprocess.run(['./predict', folder / 'signals', folder / 'levels'],
                       cwd=tmp, stdout=f, check=True)
    with (tmp / 'trace').open('rb') as f:
        require(hashlib.file_digest(f, 'sha256').hexdigest() == row['trace'])


def restore(folder, tmp, row, picture, basis, checked=None):
    packed, sha, inner_sha = row['pictures'][picture]
    raw = (folder / f"{row['id']}-{picture+2}.run").read_bytes()
    require(digest(raw) == sha)
    image = positional(raw) if basis else raw
    inner = handoff(image)
    require(digest(inner) == inner_sha)
    size = 37781 + row['main'] + 4573 + PIC[picture]
    tail = inner[-size:]
    require(tail[4800:] == image[1086 - basis*6 + packed + 4800:] + bytes(4))
    main = tail[37781:37781+row['main']]
    # The reader consumes only four side bytes. Reuse the success of the
    # previous arithmetic check for this trace, never the linked image.
    key = (row['trace'], main, tail[37781+row['main']:][:4])
    if checked is not None and checked.get('verified') == key:
        return image, inner
    (tmp / 'main').write_bytes(main)
    (tmp / 'side').write_bytes(tail[37781+row['main']:][:4573])
    with (tmp / 'trace').open('rb') as f:
        skipped = subprocess.check_output(['./events', '1'], cwd=tmp, stdin=f)
    require(int(skipped) == 8064 and (tmp / 'roundtrip').read_bytes() == main)
    if checked is not None:
        checked['verified'] = key
    return image, inner


def exhaustive(folder, tmp, rows):
    leaves = []
    best = None
    checked = {}
    for row in rows:
        replay(folder, tmp, row)
        for picture in range(2):
            for basis in range(2):
                image, inner = restore(folder, tmp, row, picture, basis, checked)
                if not basis:
                    original = inner
                else:
                    require(original == inner)
                if best is None or len(image) < len(best):
                    best = image
                leaves.append([len(image), digest(image)])
        print(row['id'], len(leaves), len(best), flush=True)
    return best, dict(leaves=leaves)


def benchmark(search, folder, cal, out):
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        prepare(folder, cal, Path(tmp))
        best, report = search(folder.resolve(), Path(tmp), inputs())
    require(digest(best) == WINNER)
    out.write_bytes(best)
    u, c = resource.getrusage(0), resource.getrusage(-1)
    report.update(wall=time.monotonic()-start, user=u.ru_utime, system=u.ru_stime,
                  child_user=c.ru_utime, child_system=c.ru_stime,
                  peak_kib=max(u.ru_maxrss, c.ru_maxrss))
    return report


def floor(rows, start, count):
    """Relax reader/picture compatibility only for a lower bound."""
    first, last = start // 4, (start + count - 1) // 4
    plans = rows[first:last+1]
    pics = [(start // 2) % 2] if count <= 2 else [0, 1]
    loader = 1086 if count == 1 and start % 2 == 0 else 1080
    return (loader + 37781 + 4573 + min(PIC[p] for p in pics) - 4
            + min(r['main'] for r in plans)
            + min(r['pictures'][p][0] for r in plans for p in pics))


def children(rows, start, count, depth):
    if depth < 3:
        groups = []
        for i in range(start // 4, (start + count) // 4):
            if groups and rows[i]['plan'][depth] == rows[i-1]['plan'][depth]:
                groups[-1][1] += 4
            else:
                groups.append([4*i, 4])
        return groups
    return [(start, count // 2), (start + count // 2, count // 2)]


def lane_prices(row):
    """Four independent 32-bit lanes, in picture then loader order."""
    base = row['main'] + 37781 + 4573 - 4
    a, b = (pic[0] + size for pic, size in zip(row['pictures'], PIC, strict=True))
    require(0 <= min(a, b, base) and base + max(a, b) + 1086 < 1 << 32)
    pair = 1 + (1 << 32)
    packed = (base * pair * (1 + (1 << 64))
              + (a + (b << 64)) * pair
              + (1086 + (1080 << 32)) * (1 + (1 << 64)))
    return [(packed >> shift) & 0xffffffff for shift in range(0, 128, 32)]


def search(rows, emit, priority=None):
    prices = [price for row in rows for price in lane_prices(row)]
    cuts, built = [], []
    best = None

    def visit(start, count, depth):
        nonlocal best
        bound = prices[start] if count == 1 else floor(rows, start, count)
        if best is not None and best <= (bound, start):
            cuts.append([depth, start, count, bound, best[1]])
            return
        if depth == 5:
            require(count == 1)
            length, sha = emit(start)
            require(length == bound)
            best = (length, start)
            built.append([start, length, sha])
            return
        nodes = children(rows, start, count, depth)
        def order(node):
            i, n = node
            bound = prices[i] if n == 1 else floor(rows, i, n)
            if priority is None:
                return (bound, i)
            return (min(priority[i:i+n]), bound, i)
        for child, size in sorted(nodes, key=order):
            visit(child, size, depth + 1)

    visit(0, len(rows)*4, 0)
    return dict(cuts=cuts, built=built, winner=best[1])


def pruned(folder, tmp, rows, priority=None):
    current = None
    winner = None
    replays = []

    def emit(index):
        nonlocal current, winner
        row = rows[index // 4]
        if current != row['id']:
            replay(folder, tmp, row)
            current = row['id']
            replays.append(current)
        winner, _ = restore(folder, tmp, row, index // 2 % 2, index % 2)
        return len(winner), digest(winner)

    report = search(rows, emit, priority)
    report['replays'] = replays
    return winner, report


def audit(report, full):
    rows = inputs()
    pairs = [(r['main'], r['pictures'][0][0], r['pictures'][1][0]) for r in rows]
    literal = '[' + ',\n   '.join(map(str, pairs)) + ']'
    require(literal in (HERE / 'BranchSearch.lean').read_text())
    leaves = full['leaves']
    require(len(leaves) == 4*len(rows) == 84)
    for i, (price, sha) in enumerate(leaves):
        row = rows[i//4]
        picture = i//2 % 2
        packed, original, _ = row['pictures'][picture]
        require(price == 1086 + packed + row['main'] + 37781 + 4573
                + PIC[picture] - 4 - 6*(i%2))
        require(len(bytes.fromhex(sha)) == 32 and (i%2 or sha == original))
    first = min(range(len(leaves)), key=lambda i: leaves[i][0])
    require(first == report['winner'] == 41 and leaves[first] == [571259, WINNER])
    expected = search(rows, lambda i: leaves[i])
    require(all(report[k] == v for k, v in expected.items()))
    built = {i for i, _, _ in report['built']}
    require(report['replays'] == [10] and built == {41})
    covered = built.copy()
    for depth, start, count, lb, w in report['cuts']:
        require(1 <= depth <= 5 and count > 0 and w in built)
        require((leaves[w][0], w) <= (lb, start))
        for j in range(start, start+count):
            require(0 <= j < len(leaves) and j not in covered and lb <= leaves[j][0])
            covered.add(j)
    require(len(covered) == len(leaves))
    return dict(minimum=leaves[first][0], predictors=len(rows),
                replayed=len(report['replays']), images=len(leaves), built=len(built))


def run(args):
    if args.audit:
        require(not args.compare and args.inputs is None)
        path = HERE / 'branch_results.json'
        data = json.loads(path.read_text())
        native = data['native']
        require(native['image'] == WINNER and native['output'] == ir.TARGET)
        require(native['size'] == 3141622 and native['exit'] == 0 and native['exact'])
        return audit(data['pruned'], data['exhaustive'])
    require(args.directory is not None)
    out = args.directory
    out.mkdir()
    report = benchmark(pruned, args.inputs, args.calgary, out/'winner.run')
    (out/'pruned.json').write_text(json.dumps(report, indent=2))
    if args.compare:
        import sys
        subprocess.run([sys.executable, HERE/'branch_search.py', args.inputs,
                        args.calgary, out], check=True)
        full = json.loads((out/'exhaustive.json').read_text())
        require((out/'winner.run').read_bytes() == (out/'exhaustive.run').read_bytes())
    else:
        full = json.loads((HERE/'branch_results.json').read_text())['exhaustive']
    return audit(report, full)


if __name__ == '__main__':
    import sys
    folder, cal, directory = map(Path, sys.argv[1:])
    full = benchmark(exhaustive, folder, cal, directory/'exhaustive.run')
    (directory/'exhaustive.json').write_text(json.dumps(full, indent=2))
