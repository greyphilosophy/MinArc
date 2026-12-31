"""Independent recipe frames for MinArc's shortest_x86 search."""
import argparse
import itertools
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from predictor import cases, clock, digest, elapsed, replay, s

HERE = Path(__file__).resolve().parent
LIMIT = 1 << 20


def articles(raw):
    pieces = raw.split(b'#! rnews ')
    if pieces[0] or len(pieces) < 2 or b'\0' in raw:
        return None
    bodies = []
    for record in pieces[1:]:
        size, sep, body = record.partition(b'\n')
        if not sep or size != str(len(body)).encode():
            return None
        bodies.append(b'\0' + body)
    return b''.join(bodies)


def resource(raw):
    if len(raw) < 272:
        return None
    start, offset, size, end = struct.unpack_from('>4I', raw)
    if (start != 256 or start + size != offset or offset + end != len(raw)
            or end < 16 or raw[offset:offset+16] != raw[:16]):
        return None
    return raw[4:8] + raw[16:offset] + raw[offset+16:]


def lanes(raw, width):
    stop = len(raw) // width * width
    return b''.join(raw[k:stop:width] for k in range(width)) + raw[stop:]


def menu(name, raw):
    if len(raw) > LIMIT:
        raise ValueError('frame exceeds reader capacity')
    transforms = {0: raw}
    if name == 'news':
        stripped = articles(raw)
        if stripped is not None:
            transforms[1] = stripped
    if name in ('obj1', 'obj2', 'geo'):
        stripped = resource(raw)
        if stripped is not None:
            transforms[128] = stripped
        for flag, data in list(transforms.items()):
            transforms[flag | 2] = lanes(data, 2)
            transforms[flag | 3] = lanes(data, 4)
    modes = {'obj1': (0, 4, 8), 'obj2': (0, 4, 8),
             'pic': (0, 12), 'geo': (0, 4)}.get(name, (0, 16))
    for (flag, data), mode, adaptive, layer in itertools.product(
            transforms.items(), modes, (0, 32), (0, 64)):
        yield flag | mode | adaptive | layer, data


def compiler(work):
    path = work/'encode'
    subprocess.run(['g++', '-std=c++17', '-O3', '-DHOST', HERE/'recipes.cpp',
                    '-o', path], check=True)
    return path


def encode(tool, recipe, data):
    stream = subprocess.check_output([tool, str(recipe)], input=data)
    return bytes([recipe]) + len(data).to_bytes(3, 'little') + stream


def image(work, frames):
    if not 1 <= len(frames) <= 255:
        raise ValueError('one through 255 independent frames required')
    backend = s.backend()
    packet = b''.join(frames)
    (work/'payload').write_bytes(packet)
    backend.tool(work, 'g++', '-std=c++17', '-Oz', '-nostdlib', '-static',
                 '-no-pie', '-fno-pie', '-ffreestanding', '-fno-exceptions',
                 '-fno-rtti', '-fno-stack-protector', '-fno-asynchronous-unwind-tables',
                 '-Wl,--build-id=none,-T,' + str(backend.BASE/'image.ld'),
                 HERE/'recipes.cpp', backend.BASE/'packet.S', '-o', 'image')
    backend.strip_sections(work/'image')
    elf = (work/'image').read_bytes()
    if not elf.endswith(packet):
        raise ValueError('unexpected packet layout')
    return elf


def search(work, files):
    start = clock()
    tool = compiler(work)
    rows, frames = [], []
    for name, raw in files.items():
        options = []
        for recipe, data in menu(name, raw):
            frame = encode(tool, recipe, data)
            options.append((len(frame), recipe, frame))
        size, key, frame = min(options)
        frames.append(frame)
        rows.append(dict(name=name, input_bytes=len(raw), selected=key, bytes=size,
                         variants=[[k, n] for n, k, _ in options]))
        print(name, key, size, flush=True)
    elf = image(work, frames)
    report = dict(rows=rows, reader=len(elf)-sum(map(len, frames)), total=len(elf),
                  sha256=digest(elf), search=elapsed(start))
    replay(elf, report, b''.join(files.values()))
    return elf, report


def manifest():
    return [line.split()[1] for line in (HERE.parent/'calgary.sha256').read_text().splitlines()]


def expected_keys(name):
    # Independent specification for the pinned Calgary corpus only.
    transforms = {'news': [0, 1], 'obj2': [0, 128, 2, 3, 130, 131],
                  'obj1': [0, 2, 3], 'geo': [0, 2, 3]}.get(name, [0])
    modes = {'obj1': [0, 4, 8], 'obj2': [0, 4, 8],
             'pic': [0, 12], 'geo': [0, 4]}.get(name, [0, 16])
    return [t+m+v for t in transforms for m in modes for v in (0, 64, 32, 96)]


def certificate(report):
    base = json.loads((HERE/'round10.json').read_text())['winner']
    rows = report['rows']
    if ([r['name'] for r in rows] != manifest()
            or report['output_sha256'] != base['output_sha256']
            or report['output_bytes'] != base['output_bytes']
            or sum(r['input_bytes'] for r in rows) != base['output_bytes']):
        raise ValueError('manifest or replay mismatch')
    def natural(x):
        if type(x) is not int or x < 0:
            raise ValueError('invalid natural')
        return x
    terms = []
    for row in rows:
        prices = [(natural(k), natural(n)) for k, n in row['variants']]
        if [k for k, n in prices] != expected_keys(row['name']) or min(
                n for k, n in prices) < 8:
            raise ValueError('invalid recipe menu')
        size, key = min((n, k) for k, n in prices)
        if (size, key) != (row['bytes'], row['selected']):
            raise ValueError('nonminimal selection')
        terms.append(f'⟨{size}, {[n for k, n in prices]}⟩')
    reader, total = natural(report['reader']), natural(report['total'])
    if reader < 64 or total != reader + sum(r['bytes'] for r in rows):
        raise ValueError('invalid ELF accounting')
    old = natural(base['total'])
    return (HERE/'Recipes.lean').read_text() + f"""
open Recipes
set_option maxRecDepth 4096
def rows : List Row := [{', '.join(terms)}]
theorem menuOK : rows.all valid = true := by decide
example : Price rows (rows.map Row.pick).sum := attained rows menuOK
example : {reader} + (rows.map Row.pick).sum = {total} := by decide
example : min {old} ({reader} + (rows.map Row.pick).sum) = {min(old,total)} := by decide
example (n : Nat) (p : Price rows n) : {min(old,total)} ≤ {reader} + n := by
  have eq : min {old} ({reader} + (rows.map Row.pick).sum) = {min(old,total)} := by decide
  rw [← eq]
  exact (portfolio {old} {reader} n rows menuOK p).2
"""


def prove(report):
    start = clock()
    subprocess.run(['lean', '-DwarningAsError=true', '--stdin'], input=certificate(report),
                   text=True, check=True)
    return elapsed(start)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calgary', type=Path, nargs='?')
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--incumbent', type=Path, help='also select against pinned round 10 ELF')
    args = parser.parse_args()
    if not any((args.calgary, args.output, args.incumbent)):
        print(prove(json.loads((HERE/'recipes.json').read_text())))
        return
    if not args.calgary or not args.output:
        parser.error('provide both the corpus and the output')
    receipt = Path(str(args.output)+'.json')
    if receipt.exists() or args.output.exists():
        parser.error('output or receipt exists')
    files = dict(cases(args.calgary))
    with tempfile.TemporaryDirectory() as folder:
        elf, report = search(Path(folder), {name: files[name] for name in manifest()})
    report['proof'] = prove(report)
    report['emitted'] = 'recipes'
    if args.incumbent:
        old = args.incumbent.read_bytes()
        pinned = json.loads((HERE/'round10.json').read_text())['winner']
        if len(old) != pinned['total'] or digest(old) != pinned['sha256']:
            raise ValueError('wrong incumbent')
        if len(old) <= len(elf):
            elf = old
            report['emitted'] = 'round10'
    report['emitted_sha256'] = digest(elf)
    report['emitted_bytes'] = len(elf)
    s.write(args.output, elf)
    with receipt.open('x') as f:
        json.dump(report, f, indent=2)
        f.write(chr(10))


if __name__ == '__main__':
    main()
