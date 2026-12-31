"""Target synthesis and optional specialization of a pinned Linux ELF."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import resource
import struct
import subprocess as sp
import tempfile
import time
import seam

HERE = Path(__file__).resolve().parent
CONTROL = '6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f'
CUTS = (0, 1, 6, 11, 13, 14)  # complete instructions before the mask loop


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def layout(control, cut):
    if digest(control) != CONTROL or cut not in CUTS:
        raise ValueError('unsupported ELF or instruction boundary')
    if not cut:
        seam.check(control,cut)
        return control
    b = bytearray(control)
    # RX sizes, mask pointer, packed end comparison and environment pointer.
    for at in (0x60, 0x68, 0xea, 0x32b, 0x38a):
        value, = struct.unpack_from('<I', b, at)
        struct.pack_into('<I', b, at, value-cut)
    # Linux uses GNU_STACK flags. Preserve flags, memsz and alignment.
    b[24] = 184
    b[184:186+cut] = b[232:232+cut] + bytes([235, 46-cut])
    del b[232:232+cut]
    seam.check(b,cut)
    return bytes(b)


def walk(count, rng):
    # Reflect at endpoints. Keep uphill moves and exhaust unseen states last.
    pos = 0
    seen = set()
    for _ in range(4*count):
        yield pos
        seen.add(pos)
        pos = abs(pos + rng.choice((-1, 1)))
        if pos == count:
            pos -= 2
    yield from sorted(set(range(count))-seen)


def clock():
    a, b = (resource.getrusage(w) for w in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))
    return [time.monotonic(), a.ru_utime+b.ru_utime, a.ru_stime+b.ru_stime]


def elapsed(start):
    return dict(zip(('wall','user','system'), [x-y for x,y in zip(clock(),start)]))


def verify(blob, data, folder):
    exe = folder/'trial'
    exe.write_bytes(blob)
    exe.chmod(0o700)
    start = clock()
    result = sp.run(['./trial'], cwd=folder, env={}, stdin=sp.DEVNULL,
                    capture_output=True, check=True)
    native = elapsed(start)
    if result.stdout != data or result.stderr:
        raise ValueError('native mismatch')
    return dict(native=native, output=digest(result.stdout))


def synthesize(data, folder, rng):
    if not 0 < len(data) < 2**24:
        raise ValueError('expected 1..16777215 target bytes')
    def run(*args, **kw):
        return sp.run(args, cwd=folder, check=True, capture_output=True, **kw).stdout
    run('g++','-std=c++17','-O3',HERE/'synth.cpp','-o','synth')
    stats = run('./synth',input=data).splitlines()
    rows = {}
    moves = list(walk(4,rng))
    for mask in dict.fromkeys(moves):
        packet = (folder/f'stream{mask}').read_bytes()
        price, *counts = map(int, stats[mask].split())
        if price != len(packet):
            raise ValueError('packet cost')
        (folder/'packet').write_bytes(packet)
        run('as','--64','--defsym',f'SIZE={len(data)}','--defsym',f'MASK={mask}',
            HERE/'reader.S','-o','reader.o')
        run('ld','-s','-z','noexecstack','reader.o','-o','direct')
        image = (folder/'direct').read_bytes()
        rows[mask] = (image, dict(mask=mask, counts=counts, packet=price,
                                 overhead=len(image)-price, **verify(image,data,folder)))
    return rows, moves


def calgary(directory):
    parts = []
    for line in (HERE.parents[1]/'calgary.sha256').read_text().splitlines():
        expected, name = line.split()
        part = (directory/name).read_bytes()
        if digest(part) != expected:
            raise ValueError(name)
        parts.append(part)
    if len(parts)!=14 or sum(map(len,parts))!=3141622:
        raise ValueError('manifest')
    return b''.join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path,help='file or Calgary directory')
    parser.add_argument('output',type=Path,help='new results directory')
    parser.add_argument('--control',type=Path,help='571314 checkpoint, Calgary only')
    parser.add_argument('--seed',type=int,default=17)
    args = parser.parse_args()
    begin = clock()
    rng = random.Random(args.seed)
    args.output.mkdir()
    data = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    report = dict(target=digest(data), size=len(data), seed=args.seed)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        rows, report['grammar_walk'] = synthesize(data,folder,rng)
        best = min((image for image,_ in rows.values()),key=len)
        report['direct'] = [dict(row,bytes=len(image),sha=digest(image))
                            for image,row in rows.values()]
        report['direct_total'] = elapsed(begin)
        (args.output/'direct.run').write_bytes(best)
        if args.control:
            if not args.target.is_dir():
                raise ValueError('Calgary only')
            control = args.control.read_bytes()
            moves = [CUTS[i] for i in walk(len(CUTS),rng)]
            report['layout_walk'] = moves
            report['layouts'] = []
            for cut in dict.fromkeys(moves):
                candidate = layout(control,cut)
                report['layouts'].append(dict(cut=cut,bytes=len(candidate),sha=digest(candidate)))
                if len(candidate)<len(best):
                    best = candidate
        report.update(winner=digest(best),bytes=len(best),selection=elapsed(begin))
        (args.output/'winner.run').write_bytes(best)
        path = args.output/'result.json'
        path.write_text(json.dumps(report,indent=2)+'\n')
        if args.control:
            report['replay'] = verify(best,data,folder)
    report['total'] = elapsed(begin)
    report['peak_KiB_self_child'] = [resource.getrusage(i).ru_maxrss for i in (0,-1)]
    path.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
