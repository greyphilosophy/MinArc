"""Compare complete compact switching readers for every mask on its chosen grid."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .switch_search import prepare, encode, verify, HERE, ROOT, stage
from .mixer import flags_for, sfx
import json
import re
import tempfile
import time


WIDTHS = (64, 256, 1024, 4096, 16384)
GC = ['-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections']
SINGLE = GC + ['-DGLN_SINGLE', '-DGLN_NIBBLE_COUNT']
SIEVE = SINGLE + ['-DGLN_GENERATE']
PROFILES = {
    'stock': [],
    'fixed': GC,
    'single': SINGLE,
    'sieve': SIEVE,
    'compact': SIEVE + ['-fno-tree-loop-im', '-fno-ipa-cp'],
    'layout': SIEVE + ['-fno-tree-loop-im', '-fno-guess-branch-probability'],
}


def build_mask(args):
    w, m, n = args
    bits = (w/f'bits{m}').read_bytes()
    grid = bits[0]
    width = WIDTHS[grid]
    fitted = sfx.compact_switch((w/'local').read_bytes(), n)[0][:10+(n+32767)//32768]
    coeff = (w/'spec').read_bytes().split(b'\n', 2)[:2]
    flags = ['-DMINARC_SWITCH_ELF', *flags_for(m, coeff)]
    folder = w/f'm{m}'
    folder.mkdir()
    offers = []
    incumbent = None
    for name, opts in PROFILES.items():
        before, wall = sfx.cpu(), time.monotonic()
        fixed = name != 'stock'
        payload = fitted + bits[int(fixed):]
        (folder/'payload').write_bytes(payload)
        extra = [f'-DGLN_FIXED={width}'] if fixed else []
        sfx.tiny(folder, n, flags+extra+opts)
        image = (folder/'image').read_bytes()
        if payload not in image:
            raise ValueError('missing embedded payload')
        offers.append(dict(profile=name, total=len(image), payload=len(payload),
                           reader=len(image)-len(payload), sha256=sfx.sha(image),
                           cpu=sfx.cpu()-before, wall=time.monotonic()-wall))
        if incumbent is None or len(image)<len(incumbent):
            incumbent = image
    (folder/'image').write_bytes(incumbent)
    chosen = min(range(len(offers)), key=lambda i:offers[i]['total'])
    grid_bits = []
    for line in (w/f'grid{m}.log').read_text().splitlines():
        size, count, tags, *uses = map(int, re.findall(r'\d+',line))
        if size != WIDTHS[len(grid_bits)] or sum(uses)!=(n+size-1)//size:
            raise ValueError('unexpected grid')
        grid_bits.append(count)
    if len(grid_bits)!=5 or grid!=min(range(5),key=lambda j:(grid_bits[j]+39)//8):
        raise ValueError('grid price')
    if (grid_bits[grid]+39)//8 != len(bits)-1:
        raise ValueError('stream price')
    result=dict(mask=m,grid=grid,bits=grid_bits,offers=offers,chosen=chosen,
                stream_sha256=sfx.sha(bits),total=len(incumbent),sha256=sfx.sha(incumbent),
                encode=json.loads((w/f'encode{m}.json').read_text()))
    (w/f'price{m}.json').write_text(json.dumps(result))
    return result


def build(w, n, jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(build_mask, [(w, m, n) for m in range(32)]))


def run(source, target, jobs=1, every=False):
    if not source.is_file() or not 1 <= source.stat().st_size <= 1<<26:
        raise ValueError('require 1 to 67108864 input bytes')
    if target.exists() or target.is_symlink():
        raise ValueError('use a new destination')
    cpu, wall = sfx.cpu(), time.monotonic()
    raw = source.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp).resolve()
        prepare(w, raw)
        encode(w, len(raw), jobs)
        rows = build(w, len(raw), jobs)
        winner = min(rows, key=lambda r:r['total'])
        checks = verify(w, raw, rows, every)
        stages = {key:json.loads((w/(key+'.json')).read_text())
                  for key in ('lean','compile','compiler','capture','trace')}
        image = (w/f"m{winner['mask']}"/'image').read_bytes()
        if sfx.sha(image) != winner['sha256']:
            raise ValueError('image changed')
        with target.open('xb') as out:
            out.write(image)
        target.chmod(0o755)
    return dict(size=len(raw),sha256=sfx.sha(raw),jobs=jobs,rows=rows,
                mask=winner['mask'],checks=checks,stages=stages,
                total_cpu=sfx.cpu()-cpu,wall=time.monotonic()-wall)
