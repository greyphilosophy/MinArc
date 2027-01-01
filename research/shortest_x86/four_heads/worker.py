"""Optional native CPU forecast worker. The emitted files are private."""
import argparse
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from . import bench as b
from .model import MENU, generate, once


def portable(name):
    src, trie = generate(name)
    return once(src, 'asm("sqrtss %1,%0":"=x"(norm):"x"(norm));',
                'norm=__builtin_sqrtf(norm);'), trie


def validate(path, expected):
    if path.stat().st_size != 4*b.d.r.N or b.d.digest(path) != expected:
        raise ValueError(f'forecast mismatch for {path.name}')


def reference():
    data = json.loads((b.HERE/'prices.json').read_text())
    b.audit(data)
    return {row['name']:row['forecast'] for row in data['rows']}


def emit(root, trace, names):
    if sys.byteorder != 'little':
        raise ValueError('the signal format is little-endian')
    b.signals(trace)
    expected = reference()
    root.mkdir(mode=0o700)
    for name in names:
        start = time.monotonic()
        with tempfile.TemporaryDirectory(dir=root) as td:
            w = Path(td)
            b.compile_model(w, name, portable)
            out = w/'forecast'
            with out.open('wb') as f:
                subprocess.run([w/'probe', trace, str(b.d.r.N)], stdout=f, check=True)
            validate(out, expected[name])
            out.rename(root/(name+'.forecast'))
        print(json.dumps(dict(name=name, sha256=expected[name], arch=platform.machine(),
                              wall=time.monotonic()-start)), flush=True)


def stage(root, cache, name, expected):
    # Import bytes only. Never compile or execute code from a worker.
    w = root/name
    w.mkdir()
    src, trie = generate(name)
    (w/'adaptive_expert.h').write_text(src)
    (w/'backoff.h').write_text(trie)
    path = w/'forecast'
    shutil.copyfile(cache/(name+'.forecast'), path)
    validate(path, expected)


def resume(root, seed, corpus, cache):
    if platform.machine() != 'x86_64' or sys.platform != 'linux':
        raise ValueError('packaging requires Linux x86-64')
    expected = reference()
    root.mkdir(mode=0o700)
    for name in MENU:
        stage(root, cache, name, expected[name])
    rows = [b.finish(root, seed, corpus, name, b.d.r.clock()) for name in MENU]
    return b.select(root, rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    emit_parser = sub.add_parser('emit')
    emit_parser.add_argument('directory', type=Path)
    emit_parser.add_argument('trace', type=Path)
    emit_parser.add_argument('--model', choices=MENU, action='append')
    resume_parser = sub.add_parser('resume')
    for arg in ('directory','seed','corpus','cache'):
        resume_parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    if args.command == 'emit':
        emit(args.directory.resolve(), args.trace.resolve(), list(dict.fromkeys(args.model or MENU)))
    else:
        result = resume(*(getattr(args,k).resolve() for k in ('directory','seed','corpus','cache')))
        print(result['winner'], result['total'])


if __name__ == '__main__':
    main()
