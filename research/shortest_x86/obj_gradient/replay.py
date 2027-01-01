"""Re-evaluate shared errors with the twelve pinned forecasts on the cache host."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from .bridge import HERE, BANK, PINS, TRACE, digest, require, generate
from ..sharing.run import reader_inputs
from ..suffix.screen import compile_model, signals
from ..capacity.models import specialize
from ..width_tiers.depth import generate as depth
from ..word_retention.models import once


def portable(_):
    # The w256-g4 specialization of PR 222, checked before porting sqrtss.
    import hashlib
    src, trie = depth('d32_fixed')
    src = specialize(once(src, '#define WIDTH 64', '#define WIDTH 256'), 64, False)
    src = once(src, '.75f*state.v[i]',
               '(i<64?0.75f:(i<128?0.875f:(i<192?0.625f:0.9375f)))*state.v[i]')
    require(hashlib.sha256(src.encode()).hexdigest() ==
            '5bb3dac736499f0fa20c5bdf82650ce5c072ebc30e6cc6e83fe3b72f205323a1', 'teacher')
    return once(src, 'asm("sqrtss %1,%0":"=x"(norm):"x"(norm));',
                'norm=__builtin_sqrtf(norm);'), trie


def replay(w, args):
    paths = []
    for name in list(BANK)[:4 if args.pilot else 12]:
        path = args.cache.resolve()/(name+'.forecast')
        if not path.is_file():
            path = path.with_name(name)
        require(digest(path) == BANK[name], name)
        paths.append(path)
    teacher = args.teacher
    if args.signals:
        signals(args.signals)
        compile_model(w, 'w256-g4', portable)
        teacher = w/'forecast'
        with teacher.open('xb') as out:
            subprocess.run([w/'probe', args.signals, '18022496'], stdout=out, check=True)
    require(digest(teacher) == TRACE, 'teacher forecast')
    reader_inputs(w)
    require(digest(w/'fork.h') == PINS['fork.h'], 'implied fields')
    (w/'side').write_bytes(bytes(4))
    report = []
    for row in json.loads((HERE/'shared_search.json').read_text())['rows']:
        i = row['plan']
        if i not in args.plans:
            continue
        (w/'generated.h').write_text(generate(i))
        subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-I',w,
                        HERE/'bridge.cpp','-o',w/'encode'], check=True)
        with teacher.open('rb') as f:
            values = subprocess.check_output([w/'encode', *paths], cwd=w, stdin=f).split()
        require(digest(w/'main') == row['stream'], 'stream')
        wrong, severe, gain, shared, hard = map(float, values[:5])
        require((wrong,severe) == ((98633,9447) if args.pilot else (96550,9241)), 'counts')
        require(abs(gain-row['gain']) < 1e-5, 'ideal')
        for label, value in [('shared',shared),('hard',hard)]:
            if args.pilot:
                require(abs(value-row[label]) < 1e-5, label)
            else:
                require(row[label+'_min_micro']-1 <= value*1e6 <= row[label+'_max_micro']+1, label)
        report.append(dict(plan=i, heads=len(paths), wrong=wrong, severe=severe,
                           shared=shared, hard=hard, gain=gain, stream=row['stream']))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--teacher', type=Path)
    group.add_argument('--signals', type=Path)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--plans', type=int, nargs='+', choices=range(-1,48), default=[1,43,39])
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(replay(Path(tmp), parser.parse_args()), indent=2))
