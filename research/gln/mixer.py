"""Search raw-byte adaptive GLn context subsets; emit a standalone ELF."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from optimization import sfx

MASKS = {0:'OCM1', 1:'nibble', 2:'transport', 4:'d2', 8:'E4', 16:'Frob3', 31:'all', 17:'nibble+Frob3'}


def flags_for(mask, coeff):
    if not mask:
        return []
    flags = [f'-DGLN_CONTEXT={mask}', f'-DGLN_ID="{chr(64+mask)}"']
    for bit, name, row in zip((4, 8), ('D2', 'E4'), coeff):
        if mask & bit:
            flags.append('-DGLN_'+name+'='+row.decode())
    return flags


def trial(args):
    root, mask, coeff = args
    work = root/str(mask)
    work.mkdir()
    raw = (root/'raw').read_bytes()
    flags = flags_for(mask, coeff)
    result = dict(mask=mask, name=MASKS[mask])
    cpu, wall = sfx.cpu(), time.monotonic()

    def mark(key):
        nonlocal cpu, wall
        now, stamp = sfx.cpu(), time.monotonic()
        result[key] = dict(cpu=now-cpu, wall=stamp-wall)
        cpu, wall = now, stamp

    sfx.tool(work, 'g++', '-O3', *flags, ROOT/'core/online.cpp', '-lz', '-o', 'encoder')
    mark('compile')
    packet = sfx.tool(work, './encoder', 'c', root/'raw')
    magic = b'GLC'+bytes([64+mask]) if mask else b'OCM1'
    if packet[:4] != magic or int.from_bytes(packet[4:8], 'little') != len(raw):
        raise ValueError('invalid frame')
    payload = packet[12:]
    (work/'payload').write_bytes(payload)
    mark('encode')
    sfx.tiny(work, len(raw), ['-DONLINE', *flags])
    image = (work/'image').read_bytes()
    mark('build')
    recovered = sfx.tool(work, './image')
    mark('decode')
    if recovered != raw:
        raise ValueError('failed recovery: '+MASKS[mask])
    result.update(total=len(image), payload=len(payload), overhead=len(image)-len(payload),
                  recovered_sha256=sfx.sha(recovered), image_sha256=sfx.sha(image),
                  peak_process_kib=max(u.ru_maxrss for u in sfx.usage()))
    print(MASKS[mask], len(image), file=sys.stderr, flush=True)
    return result


def run(source, target, jobs=1):
    start, wall = sfx.cpu(), time.monotonic()
    if not source.is_file() or not 1 <= source.stat().st_size <= 1<<26:
        raise ValueError('require 1 to 67108864 bytes')
    if target.exists() or target.is_symlink():
        raise ValueError('use a new destination')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        raw = source.read_bytes()
        (root/'raw').write_bytes(raw)
        spec = sfx.tool(root, 'lean', '--run', ROOT/'research/gln/Gln.lean')
        d2, e4, tables = spec.split(b'\n', 2)
        if len(tables) != 7*65536:
            raise ValueError('bad Lean output')
        setup = sfx.cpu()-start
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            rows = list(pool.map(trial, [(root, m, (d2, e4)) for m in MASKS]))
        best = rows[sfx.choose([r['total'] for r in rows])]
        with target.open('xb') as out:
            out.write((root/str(best['mask'])/'image').read_bytes())
        target.chmod(0o755)
    return dict(size=len(raw), sha256=sfx.sha(raw), jobs=jobs, setup_cpu=setup,
                rows=rows, winner=best['name'], total_cpu=sfx.cpu()-start,
                wall=time.monotonic()-wall)
