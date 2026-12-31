"""Full 32-mask search for the compact switching ELF."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
import time
from .mixer import ROOT, sfx, flags_for

HERE = ROOT/'research/gln'


def stage(w, name, *args, **kwargs):
    # An isolated measurement parent keeps parallel children separate.
    subprocess.run([sys.executable, HERE/'measure.py', name+'.json', *args],
                   cwd=w, check=True, **kwargs)


def prepare(w, raw):
    (w/'raw').write_bytes(raw)
    with (w/'spec').open('wb') as f:
        stage(w, 'lean', 'lean', '--run', HERE/'Gln.lean', stdout=f)
    coeff = (w/'spec').read_bytes().split(b'\n', 2)[:2]
    stage(w, 'compile', 'g++', '-O3', '-DGLN_CAPTURE',
          ROOT/'core/outcome/main.cpp', '-lz', '-o', 'base')
    stage(w, 'compiler', 'g++', '-O3', *flags_for(31, coeff),
          HERE/'switch.cpp', '-lz', '-o', 'search')
    with (w/'base.log').open('wb') as f:
        stage(w, 'capture', './base', 'encode', 'raw', 'ocm', 'adaptive', 'local', stderr=f)


def encode(w, n, jobs):
    packet = (w/'local').read_bytes()
    sfx.compact_switch(packet, n)
    (w/'metadata').write_bytes(packet[12:25+(n+32767)//32768])
    stage(w, 'trace', './search', str(n), '-1')
    (w/'base.bin').unlink()

    def one(m):
        with (w/f'grid{m}.log').open('wb') as f:
            stage(w, f'encode{m}', './search', str(n), str(m), stderr=f)
        print('Encoded subset', m, file=sys.stderr, flush=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(one, range(32)))
    (w/'points').unlink()
    if packet[26+(n+32767)//32768:] != (w/'bits0').read_bytes():
        raise ValueError('empty subset differs from stock OCSW')


def link(w, m):
    n = (w/'raw').stat().st_size
    packet = (w/'local').read_bytes()
    header = sfx.compact_switch(packet, n)[0][:10+(n+32767)//32768]
    bits = (w/f'bits{m}').read_bytes()
    payload = header+bits
    coeff = (w/'spec').read_bytes().split(b'\n', 2)[:2]
    folder = w/f'm{m}'
    folder.mkdir()
    (folder/'payload').write_bytes(payload)
    before, start = sfx.cpu(), time.monotonic()
    sfx.tiny(folder, n, ['-DMINARC_SWITCH_ELF', *flags_for(m, coeff)])
    image = (folder/'image').read_bytes()
    grids = []
    for line in (w/f'grid{m}.log').read_text().splitlines():
        numbers = list(map(int,re.findall(r'\d+',line)))
        width, count, tags, *uses = numbers
        regions = (n+width-1)//width
        if len(uses)!=4 or sum(uses)!=regions:
            raise ValueError('invalid grid')
        grids.append(dict(width=width, bits=count, tags=tags, closing=2*regions,
                          uses=uses, stream_bytes=(count+39)//8))
    if len(grids)!=5 or bits[0]!=min(range(5),key=lambda j:grids[j]['stream_bytes']):
        raise ValueError('grid choice')
    grid = grids[bits[0]]
    if len(bits)!=1+grid['stream_bytes'] or payload not in image:
        raise ValueError('payload accounting')
    row = dict(mask=m, grids=grids, grid=bits[0], payload=len(payload),
               other=len(image)-len(payload), total=len(image), sha256=sfx.sha(image),
               build_cpu=sfx.cpu()-before, build_wall=time.monotonic()-start,
               encode=json.loads((w/f'encode{m}.json').read_text()))
    (w/f'row{m}.json').write_text(json.dumps(row))


def links(w, jobs):
    def one(m):
        subprocess.run([sys.executable, '-c',
                        'from research.gln.switch_search import *; link(Path(sys.argv[1]),int(sys.argv[2]))',
                        w, str(m)], cwd=ROOT, check=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(one, range(32)))
    return [json.loads((w/f'row{m}.json').read_text()) for m in range(32)]


def verify(w, raw, rows, every=False):
    best = min(rows, key=lambda r:r['total'])
    # The batch decoder only sees common fitted metadata and 32 streams.
    # Make the original, training trace and intermediate OCM packets unavailable.
    for name in ['raw','ocm','adaptive','local']:
        (w/name).unlink()
    checks = {}
    def check(key, *args):
        with (w/'decoded').open('wb') as out:
            stage(w, key, *args, stdout=out)
        if (w/'decoded').read_bytes()!=raw:
            raise ValueError(key+' recovery failed')
        checks[key] = json.loads((w/(key+'.json')).read_text())
    check('batch','./search',str(len(raw)),'-2')
    for m in (range(32) if every else dict.fromkeys([best['mask'],0,31])):
        check(f'replay{m}',f'./m{m}/image')
    return checks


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
        rows = links(w, jobs)
        winner = min(rows, key=lambda r:r['total'])
        checks = verify(w, raw, rows, every)
        stages = {key: json.loads((w/(key+'.json')).read_text())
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
