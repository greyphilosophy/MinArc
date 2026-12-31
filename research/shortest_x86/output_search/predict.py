"""Build and compare complete x86-64 predictive programs, including the reader."""
import argparse
import json
from optimality import incumbent
from pathlib import Path
import resource
import subprocess as sp
import tempfile

from search import HERE, calgary, clock, digest, elapsed, verify

# (history orders, shared functions, extended contexts, learning shift, hash bits)
SHORT = (1, 2, 3, 4, 6, 8, 12, 16)
MODELS = [
    ((), 0, 0, 16, 12),
    ((1, 2, 3, 4), 0, 0, 16, 22),
    (SHORT, 1, 0, 16, 24),
    (SHORT, 2, 0, 16, 24),
    (SHORT, 3, 0, 16, 24),
    (SHORT, 3, 1, 16, 24),
    (SHORT, 3, 1, 17, 25),
    (SHORT, 3, 1, 15, 25),
    (SHORT, 3, 1, 14, 25),
    (SHORT, 3, 1, 13, 25),
    (SHORT, 3, 1, 12, 25),
    (SHORT, 3, 1, 11, 25),
    (SHORT, 3, 1, 10, 25),
]


def command(folder, *args, data=None):
    return sp.run(args, cwd=folder, input=data, stdout=sp.PIPE, check=True).stdout


def tokens(folder, target):
    command(folder, 'g++', '-std=c++17', '-O3', HERE/'synth.cpp', '-o', 'synth')
    command(folder, './synth', '96', '192', '1', data=target)
    return (folder/'stream3').read_bytes()


def build(folder, target, source, index, tokenized, *, definitions=(), policy=0, gains=None):
    start = clock()
    orders, functions, extra, shift, bits = MODELS[index]
    flags = ['gcc', '-std=c11', '-Wall', '-Werror', '-fno-pie',
             f'-DSIZE={len(source)}', f'-DORDER={sum(1<<i for i in orders)}',
             f'-DMIX={functions}', f'-DEXTRA={extra}', f'-DRATE={shift}', f'-DBITS={bits}']
    if policy:
        if index != 9 or tokenized or policy not in range(1, 10):
            raise ValueError('invalid adaptive production')
        flags.append(f'-DPOLICY={policy}')
    if policy == 9:
        if not gains or len(gains)!=3 or any(type(v)!=int or v<1 or v>16 for v in gains):
            raise ValueError('invalid gains')
        flags.extend(f'-D{name}_GAIN={v}' for name,v in zip(('GLOBAL','LOCAL','CONTEXT'),gains))
    flags.extend(definitions)
    command(folder, *flags, '-O3', '-DENCODE', '-no-pie', HERE/'predict.c', '-o', 'encode')
    packet = command(folder, './encode', data=source)
    (folder/'packet').write_bytes(packet)
    encode = elapsed(start)
    command(folder, *flags, '-Os', '-ffreestanding', '-fno-stack-protector',
            '-c', HERE/'predict.c', '-o', 'decode.o')
    symbols = [f'SIZE={len(target)}']
    if tokenized:
        symbols += ['PREDICT=1', 'LIT=96', 'SPLIT=192', 'COMPACT=1', 'MASK=3']
    defs = [arg for sym in symbols for arg in ('--defsym', sym)]
    command(folder, 'as', '--64', *defs, HERE/('reader.S' if tokenized else 'direct.S'),
            '-o', 'emit.o')
    command(folder, 'ld', '-s', '-T', HERE/'predict.ld', 'decode.o', 'emit.o', '-o', 'image')
    image = (folder/'image').read_bytes()
    replay = verify(image, target, folder)
    row = dict(index=index, tokens=tokenized, source=len(source), packet=len(packet),
               overhead=len(image)-len(packet), bytes=len(image), sha=digest(image),
               encode_with_compile=encode, **replay, total=elapsed(start))
    return image, row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    start = clock()
    target = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if not 0 < len(target) < 1<<24:
        parser.error('expected 1..16777215 bytes')
    args.out.mkdir()
    rows = []
    report = dict(target=digest(target), size=len(target), models=MODELS, rows=rows)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for tokenized in (False, True):
            parse = clock()
            source = tokens(folder, target) if tokenized else target
            if tokenized:
                report['parse_including_compile'] = elapsed(parse)
            for i in range(8 if tokenized else len(MODELS)):
                image, row = build(folder, target, source, i, tokenized)
                rows.append(row)
                if row['bytes'] < report.get('bytes', 1<<40):
                    (args.out/'winner.run').write_bytes(image)
                    report.update(winner=row['sha'], bytes=len(image))
                report['total'] = elapsed(start)
                report['peak_KiB_self_child'] = [resource.getrusage(j).ru_maxrss for j in (0,-1)]
                report['optimality'] = incumbent(report)
                (args.out/'prediction.json').write_text(json.dumps(report,indent=2)+'\n')
                print(tokenized, i, len(image), row['total'], flush=True)


if __name__ == '__main__':
    main()
