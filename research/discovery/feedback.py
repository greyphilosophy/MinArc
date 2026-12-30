"""Score byte proposals and causal residual transforms with OCM1's own probabilities."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import resource
import tempfile
import time

import numpy as np

from .bench import BLOCK, ROOT, discover, sfx

MODES = ['identity', 'conditional', 'annihilator', 'symmetry',
         'parity-3', 'parity-129', 'parity-257', 'parity-65793']


def trace(args):
    tool, path, data = args
    t = sfx.cpu()
    path.mkdir()
    (path/'raw').write_bytes(data)
    sfx.tool(path, tool, '-1', 'raw', '0', '0')
    if (path/'trace').stat().st_size != len(data)*32:
        raise ValueError('trace size')
    return sfx.cpu()-t


def entropy(path):
    # Descriptive (in-sample) conditional entropy at exact probability values.
    counts = np.zeros(131074, dtype=np.int64)
    with path.open('rb') as stream:
        while (words := np.fromfile(stream, dtype=np.uint32, count=1<<20)).size:
            counts += np.bincount(words, minlength=len(counts))

    def mass(x):
        n = x[x > 0].astype(float)
        return (n*np.log2(n)).sum()
    return float((mass(counts.reshape(-1, 2).sum(axis=1))-mass(counts))/8)


def candidate(args):
    tool, path, name, mode, folder, raw, plan, start, end = args
    t = sfx.cpu()
    path.mkdir()
    costs = sfx.tool(path, tool, str(mode), folder/'trace', str(start*8), str(end*8))
    prefix, region, suffix = map(float, costs.split())
    flags = ['-DONLINE']
    payload = (path/'payload').stat().st_size
    if mode:
        flags.append(f'-DERROR_ROUTE={mode}')
    if plan:
        with (path/'payload').open('ab') as stream:
            stream.write(plan)
        flags.append(f'-DOPERATOR_PLAN={payload}')
    enc = sfx.cpu()
    sfx.tiny(path, len(raw), flags)
    image = (path/'image').read_bytes()
    built = sfx.cpu()
    recovered = sfx.tool(path, './image')
    decoded = sfx.cpu()
    if recovered != raw:
        raise ValueError(name+' mismatch')
    return dict(name=name, payload=payload, selectors=len(plan),
                reader=len(image)-payload-len(plan), total=len(image),
                encode=enc-t, link=built-enc, decode=decoded-built,
                ideal_bytes=None if mode else [prefix, region, suffix],
                sha256=sfx.sha(image), recovered=sfx.sha(recovered),
                peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


def run(source, output, jobs):
    wall, t = time.monotonic(), sfx.cpu()
    checks = []
    if source.is_dir():
        parts = []
        for line in (ROOT/'research/calgary.sha256').read_text().splitlines():
            h, name = line.split()
            data = (source/name).read_bytes()
            if sfx.sha(data) != h:
                raise ValueError(name)
            parts.append(data)
            checks.append((name, len(data), h))
        raw = b''.join(parts)
    else:
        raw = source.read_bytes()
    if not 1 <= len(raw) <= 1 << 26:
        raise ValueError('expected 1 byte to 64 MiB')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        tool = base/'score'
        sfx.tool(base, 'g++', '-O3', Path(__file__).with_name('trace.cpp'), '-o', tool)
        compiled = sfx.cpu()
        routes = {'raw': (raw, b'', 0)}
        changed = []
        for name, data, plan, gain in discover(raw):
            if any(data == existing[0] for existing in routes.values()):
                continue
            routes['byte-'+name] = (data, plan, gain)
            changed.extend(i for i, tag in enumerate(plan[::3]) if tag)
        start = min(changed, default=0)*BLOCK
        end = min(len(raw), (max(changed)+1)*BLOCK) if changed else len(raw)
        ready = sfx.cpu()
        with ProcessPoolExecutor(jobs) as pool:
            times = list(pool.map(trace, [(tool, base/n, d) for n, (d, _, _) in routes.items()]))
            before = time.process_time()
            conditional = entropy(base/'raw'/'trace')
            diagnostic = time.process_time()-before
            work = [(tool, base/name, name, mode, base/'raw', raw, b'', start, end)
                    for mode, name in enumerate(MODES)]
            for name, (_, plan, _) in routes.items():
                if plan:
                    work.append((tool, base/(name+'-elf'), name, 0, base/name,
                                 raw, plan, start, end))
            rows = list(pool.map(candidate, work))
        ref = rows[0]
        for row in rows[len(MODES):]:
            _, plan, gain = routes[row['name']]
            row['proxy_saving'] = gain
            row['plan_hex'] = plan.hex()
            row['impact'] = [x-y for x, y in zip(row['ideal_bytes'], ref['ideal_bytes'])]
            row['predicted_delta'] = sum(row['impact']) + row['total']-row['payload']-ref['reader']
            row['predicted_accept'] = row['predicted_delta'] < 0
        # Full arithmetic replay and verified ELF length override any estimate.
        best = min(rows, key=lambda r: r['total'])
        folder = best['name'] + ('-elf' if best['selectors'] else '')
        image = (base/folder/'image').read_bytes()
        check = sfx.cpu()
        recovered = sfx.tool(base, base/folder/'image')
        if recovered != raw or sfx.sha(image) != best['sha256']:
            raise ValueError('winner')
        offset = 0
        for name, n, digest in checks:
            if sfx.sha(recovered[offset:offset+n]) != digest:
                raise ValueError(name)
            offset += n
        with output.open('xb') as stream:
            stream.write(image)
        output.chmod(0o755)
        done = sfx.cpu()
        return dict(size=len(raw), source=sfx.sha(raw), files=checks, jobs=jobs,
                    region=[start, end], setup=compiled-t, discovery=ready-compiled,
                    trace_cpu=dict(zip(routes, times)), entropy_cpu=diagnostic,
                    empirical_H_bytes=conditional, cpu=done-t, replay=done-check,
                    wall=time.monotonic()-wall, rows=rows, winner=best['name'])
