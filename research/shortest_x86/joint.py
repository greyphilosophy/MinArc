"""Joint Calgary experiment for the x86-64 optimizer."""

import argparse
import os
from pathlib import Path
import tempfile
import shutil
import subprocess
import json
from historical import build, cases, certified, clock, digest, elapsed, s
from pasqda.joint import PROFILES, MIXES, adapt, extract, probe
from predictor import replay
from five import candidate

DECISIONS = 22947440


def collect(src, profile, folder, teacher, target):
    folder.mkdir(exist_ok=True)
    t = clock()
    (folder / 'probe.cpp').write_text(probe(src, profile))
    subprocess.run(
        [
            'g++',
            '-O3',
            '-fpermissive',
            '-fwrapv',
            '-fno-strict-aliasing',
            '-w',
            '-I',
            folder.parent,
            'probe.cpp',
            '-o',
            'probe',
        ],
        cwd=folder,
        check=True,
    )
    build = elapsed(t)
    with tempfile.TemporaryDirectory(dir=folder) as w, (folder / 'pairs').open('wb') as f, open(
        teacher or '/dev/null', 'rb'
    ) as inp:
        t = clock()
        subprocess.run(
            [folder / 'probe', folder.parent / '1'],
            cwd=w,
            env={},
            stdout=f,
            stdin=inp,
            check=True,
            timeout=1200,
        )
        names = [p.name for p in sorted(Path(w).iterdir())]
        if names != [
            line.split()[1] for line in (s.ROOT.parent / 'calgary.sha256').read_text().splitlines()
        ]:
            raise ValueError('Calgary filenames')
        if b''.join((Path(w) / name).read_bytes() for name in names) != target:
            raise ValueError('teacher replay')
        if f.tell() != 6 * DECISIONS:
            raise ValueError('wrong decision count')
        return dict(build=build, run=elapsed(t), output_sha256=digest(target))


def link(folder, profile, mix, packet, small=True):
    t = clock()
    header = (s.ROOT / 'pasqda/joint.h').read_text()
    if profile in ('history', 'joint'):
        header = header.replace('++fnu==2', '++fnu==1')
    with tempfile.TemporaryDirectory() as w:
        blob, row = build(
            packet,
            False,
            Path(w),
            flags=['-fno-inline-functions-called-once'],
            adapter=lambda p, _: (adapt(folder, profile, mix, small), p),
            run_header=header,
        )
    row.update(
        profile=profile, mix=mix, compact=small, build=elapsed(t), stream_sha256=digest(packet)
    )
    return blob, row


def encoder(folder):
    t = clock()
    subprocess.run(
        ['g++', '-O3', '-std=c++17', s.ROOT / 'pasqda/recode.cpp', '-o', folder / 'recode'],
        check=True,
    )
    return elapsed(t)


def validator(folder):
    t = clock()
    subprocess.run(
        ['g++', '-O3', '-std=c++17', s.ROOT / 'pasqda/validate.cpp', '-o', folder / 'validate'],
        check=True,
    )
    return elapsed(t)


def validate(folder, profile, pairs, original):
    t = clock()
    with pairs.open('rb') as f, subprocess.Popen(
        [folder / 'validate'], cwd=folder / profile, stdin=subprocess.PIPE
    ) as process:
        process.stdin.write(original[-5702:-5698])
        shutil.copyfileobj(f, process.stdin)
        process.stdin.close()
        if process.wait():
            raise ValueError('interval replay failed')
    return elapsed(t)


def rank(folder, profile, pairs, original):
    w = folder / profile
    w.mkdir(exist_ok=True)
    t = clock()
    with pairs.open('rb') as f:
        subprocess.run([folder / 'recode'], cwd=w, stdin=f, check=True)
    result = dict(encode=elapsed(t), builds=[])
    for mix in MIXES:
        main = (w / (mix + '.bin')).read_bytes()
        if profile == 'rh' and mix == 'rh' and main != original[:-5702]:
            raise ValueError('reference stream failed byte-identical re-encoding')
        blob, row = link(folder, profile, mix, main + original[-5702:])
        result['builds'].append(row)
        (w / (mix + '.elf')).write_bytes(blob)
    result['validate'] = validate(folder, profile, pairs, original)
    return result


def entries(report):
    return [r for group in report['profiles'] for r in group['builds']]


def select(report):
    rows = entries(report)
    expected = [(p, m) for p in PROFILES for m in MIXES]
    if [(r['profile'], r['mix']) for r in rows] != expected:
        raise ValueError('incomplete or reordered search')
    return min(rows + report['controls'], key=lambda r: r['total'])


def prove(report):
    t = clock()
    winner = select(report)
    rows = entries(report)
    prices = []
    proof = (s.ROOT / 'Joint.lean').read_text() + '\nopen Joint\n'
    keys = [(PROFILES.index(r['profile']), MIXES.index(r['mix'])) for r in rows]
    proof += f'example : ({keys} : List (Nat × Nat)) = grid := by decide\n'
    for row in rows + report['controls']:
        prices.append(row['total'])
        proof += f"example : {row['code']} + {row['other']} + {row['payload']} = {row['total']} := by decide\n"
    proof += f"example : best {prices} {winner['total']} = true := by decide\n"
    subprocess.run(['lean', '-DwarningAsError=true', '--stdin'], input=proof, text=True, check=True)
    return elapsed(t)


def required(report):
    # Replay both controls, the compact original, the full 50:50 hybrid, and every tie.
    rows = entries(report)
    price = select(report)['total']
    checks = (
        report['controls']
        + [rows[0]]
        + [r for r in rows if r['total'] == price or (r['profile'], r['mix']) == ('joint', 'half')]
    )
    return list({row['sha256']: row for row in reversed(checks)}.values())


def finish(report, target):
    winner = select(report)
    for row in required(report):
        if row.get('output_sha256') != digest(target) or row.get('output_bytes') != len(target):
            raise ValueError('unverified result')
    report['selected'] = winner['sha256']
    report['lean'] = prove(report)
    cpu = dict(
        prepare=report['prepare']['cpu_s'],
        encoder_build=report['encoder']['cpu_s'],
        lean=report['lean']['cpu_s'],
    )
    for k in ('build', 'run'):
        cpu['capture_' + k] = sum(group['probe'][k]['cpu_s'] for group in report['profiles'])
    cpu['validator_build'] = report['validator']['cpu_s']
    cpu['validate'] = sum(group['validate']['cpu_s'] for group in report['profiles'])
    cpu['encode'] = sum(group['encode']['cpu_s'] for group in report['profiles'])
    for k in ('build', 'audit', 'replay'):
        cpu[k] = sum(r[k]['cpu_s'] for r in entries(report) + report['controls'] if k in r)
    report['cpu_seconds'] = {k: round(v, 6) for k, v in cpu.items()}
    report['phase_cpu_s'] = round(sum(cpu.values()), 6)


def optimize(folder, skibi, rh, calgary, library):
    t = clock()
    target = dict(cases(calgary))['calgary-solid']
    original = extract(rh, folder)
    src = (folder / 'd.c').read_text()
    report = dict(
        prepare=elapsed(t),
        controls=[],
        profiles=[],
        encoder=encoder(folder),
        validator=validator(folder),
    )
    for name, (blob, row) in [
        ('skibi', candidate(skibi, (0, 0, 1, 1))),
        ('original', link(folder, 'rh', 'rh', original, False)),
    ]:
        row.update(profile=name, mix='control')
        (folder / (name + '.elf')).write_bytes(blob)
        report['controls'].append(row)
    teacher = folder / 'rh' / 'pairs'
    for profile in PROFILES:
        w = folder / profile
        probe_cost = collect(src, profile, w, None if profile == 'rh' else teacher, target)
        result = rank(folder, profile, w / 'pairs', original)
        result['probe'] = probe_cost
        report['profiles'].append(result)
        if profile != 'rh':
            (w / 'pairs').unlink()
    teacher.unlink()
    for row in required(report):
        p, m = row['profile'], row['mix']
        path = folder / (p + '.elf') if m == 'control' else folder / p / (m + '.elf')
        blob = path.read_bytes()
        if digest(blob) != row['sha256']:
            raise ValueError('ELF hash')
        replay(blob, row, target)
        if library and m != 'control':
            t = clock()
            row['resolved'] = certified.audit(
                blob, row, os.environ.get('RATTLE_LEAN', 'lean'), library
            )
            row['audit'] = elapsed(t)
        if row['sha256'] == select(report)['sha256']:
            best = blob
    finish(report, target)
    return best, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pc_ha', type=Path)
    parser.add_argument('cc589_zip', type=Path)
    parser.add_argument('calgary', type=Path)
    parser.add_argument('--rattle', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    start = clock()
    with tempfile.TemporaryDirectory() as folder:
        image, receipt = optimize(
            Path(folder),
            args.pc_ha.read_bytes(),
            args.cc589_zip.read_bytes(),
            args.calgary,
            args.rattle,
        )
    if args.output:
        s.write(args.output, image)
    receipt['run'] = elapsed(start)
    print(json.dumps(receipt, indent=2))
