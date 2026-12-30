"""Exact compact reader pricing after bounded prediction-error discovery."""
from pathlib import Path
import json
import time
import resource
import tempfile
import subprocess
import os

from optimization import sfx

HERE = Path(__file__).resolve().parent


def prepare(source, work):
    start, wall = sfx.cpu(), time.monotonic()
    if source.is_dir():
        parts = []
        for line in (HERE.parent/'calgary.sha256').read_text().splitlines():
            digest, name = line.split()
            part = (source/name).read_bytes()
            if sfx.sha(part) != digest:
                raise ValueError(name)
            parts.append(part)
        raw = b''.join(parts)
    else:
        raw = source.read_bytes()
    if not 1 <= len(raw) <= 1 << 26:
        raise ValueError('expected 1 byte to 64 MiB')
    (work/'raw').write_bytes(raw)
    os.environ['OMP_NUM_THREADS'] = '2'
    sfx.tool(work, 'g++', '-std=c++17', '-O3', '-fopenmp', '-DDISCOVERY_TRACE',
             sfx.CORE/'outcome/main.cpp', '-lz', '-o', 'fit')
    built = sfx.cpu()
    sfx.tool(work, './fit', 'encode', 'raw', 'ocm', 'adaptive', 'local')
    encoded = sfx.cpu()
    packet, _ = sfx.compact_switch((work/'local').read_bytes(), len(raw))
    (work/'original').write_bytes(packet)
    if sfx.tool(work, './fit', 'decode', 'local') != raw:
        raise ValueError('baseline native replay')
    if (work/'decisions').stat().st_size != len(raw)*64:
        raise ValueError('trace size')
    row = dict(size=len(raw), source=sfx.sha(raw), setup=built-start, fit=encoded-built,
               trace=sfx.cpu()-encoded, wall=time.monotonic()-wall,
               child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    (work/'setup.json').write_text(json.dumps(row))


def measure(args):
    work, index, name, route, tags, bits = args
    t = sfx.cpu()
    raw = (work/'raw').read_bytes()
    original = (work/'original').read_bytes()
    framing = 11+(len(raw)+32767)//32768
    stream = (work/f'stream{index}').read_bytes()
    packet = original[:framing]+stream
    if not index and packet != original:
        raise ValueError('baseline recoding diverged')
    if (bits+7)//8 != len(stream):
        raise ValueError('bit ledger')
    folder = work/name
    folder.mkdir()
    (folder/'payload').write_bytes(packet)
    a, b, c, depth = map(int, route[:4])
    flags = ['-DMINARC_SWITCH_ELF']
    if depth:
        flags += [f'-DDISCOVERY_MASK={a}u', f'-DDISCOVERY_SECOND={b}u',
                  f'-DDISCOVERY_THIRD={c}u', f'-DDISCOVERY_DEPTH={depth}']
    sfx.tiny(folder, len(raw), flags)
    image = (folder/'image').read_bytes()
    built = sfx.cpu()
    decoded = subprocess.check_output([folder/'image'], cwd=folder)
    done = sfx.cpu()
    if decoded != raw:
        raise ValueError(name+' mismatch')
    sample, tail, sampled, count, full, impact, n, suffix, cheap, exact, encode = route[4:]
    result = dict(name=name, masks=[a,b,c], depth=depth, stream=len(stream), framing=framing,
                tags=tags, bits=bits, padding=8*len(stream)-bits, total=len(image),
                reader=len(image)-len(packet), sha256=sfx.sha(image), recovered=sfx.sha(decoded),
                sample_decisions=int(sampled), sample_pairs_bits=int(count),
                paired_suffix_bits=int(suffix), sample_delta_bytes=sample*n/sampled/8,
                paired_delta_bytes=full/8, predicted_tail_bytes=tail*suffix/count/8 if count else None,
                measured_tail_bytes=impact/8, sample_cpu=cheap, paired_cpu=exact, encode=encode,
                build=built-t, decode=done-built,
                peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    (folder/'receipt.json').write_text(json.dumps(result))
    return result


def finish(work, output, jobs):
    from concurrent.futures import ProcessPoolExecutor
    t, wall = sfx.cpu(), time.monotonic()
    report = json.loads((work/'setup.json').read_text())
    original = (work/'original').read_bytes()
    width = (64,256,1024,4096,16384)[original[10+(report['size']+32767)//32768]]
    sfx.tool(work, 'g++', '-O3', '-std=c++17', HERE/'search.cpp', '-o', 'search')
    compiled = sfx.cpu()
    stats = list(map(int, sfx.tool(work, './search', str(width)).split()))
    routes = [list(map(float, line.split())) for line in (work/'routes').read_text().splitlines()]
    names = ('baseline','lag','higher','joint','recursive','combined')
    if len(routes) != len(names) or len(stats) != 2*len(names):
        raise ValueError('incomplete search')
    tasks = [(work, i, name, routes[i], *stats[2*i:2*i+2]) for i, name in enumerate(names)]
    ranked = [line.split() for line in (work/'masks').read_text().splitlines()]
    searched = sfx.cpu()
    with ProcessPoolExecutor(jobs) as pool:
        rows = list(pool.map(measure, tasks))
    best = min(rows, key=lambda r: r['total'])
    image = (work/best['name']/'image').read_bytes()
    if sfx.sha(image) != best['sha256']:
        raise ValueError('winner hash')
    with output.open('xb') as f:
        f.write(image)
    output.chmod(0o755)
    report.update(jobs=jobs, width=width, search_build=compiled-t, search=searched-compiled,
                  masks=len(ranked), top=[(int(x),float(y)) for x,y in ranked[:3]],
                  rows=rows, winner=best['name'], second_cpu=sfx.cpu()-t,
                  second_wall=time.monotonic()-wall)
    report['cpu'] = sum(report[k] for k in ('setup','fit','trace','second_cpu'))
    return report


def run(source, output, jobs):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as d:
        prepare(source, Path(d))
        return finish(Path(d), output, jobs)
