"""Opt-in x86 search. Run python -m research.shortest_x86.capacity.competition_dual FILE."""
from concurrent.futures import ThreadPoolExecutor
import struct
import json
from pathlib import Path
import subprocess
import tempfile
import time

from .. import standalone
from optimization import sfx

# C++ mode, expert count, per-expert recurrent width
PLANS = {
    'single256': (0, 1, 256),
    'parallel': (1, 2, 128),
    'residual': (2, 2, 128),
    'specialized': (3, 2, 128),
    'competitive': (4, 2, 128),
    'parallel4': (1, 4, 64),
    'parallel8': (1, 8, 32),
    'parallel4x32': (1, 4, 32),
    'parallel4x96': (1, 4, 96),
    'parallel4x128': (1, 4, 128),
}
MODES = tuple(PLANS)
SOURCE = Path(__file__).resolve().with_suffix('.cpp')


def replay(image, data):
    with tempfile.TemporaryDirectory() as empty:
        start = time.monotonic()
        out = subprocess.check_output([image], cwd=empty, stdin=subprocess.DEVNULL,
                                      timeout=900, env={})
        if out != data:
            raise ValueError('standalone mismatch')
        return round(time.monotonic()-start, 3)


def candidate(data, mode):
    return build_plan(data, MODES[mode], PLANS[MODES[mode]], verify=True)


def build_plan(data, name, plan, *, verify, rate64=2, differ=0, block=0, decay=False, transfer=0, aux=(0,0,0), guide=None, phase=None, partition=None, competition=None, reuse=0, fused=False, pair=None, corpus=None):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        architecture, count, width = plan
        flags = ['g++', '-std=c++17', '-ffp-contract=off', '-march=x86-64',
                 f'-DAUX_END={aux[0]}', f'-DAUX_RATE={aux[1]}', f'-DAUX_FOLD={aux[2]}',
                 f'-DTRANSFER={transfer}', f'-fno-math-errno', f'-DSAT_DECAY={int(decay)}', f'-DSAT_BLOCK={block}', f'-DDIFFER={differ}', f'-DRATE64={rate64}', f'-DMODE={architecture}', f'-DPARALLEL={count}', f'-DEXPERT_WIDTH={width}', f'-DLENGTH={len(data)}']
        expected = data
        if corpus is not None:
            from .neural_order import layout
            if (pair or competition or reuse or partition or transfer or block or aux[0]
                    or plan[0]!=1 or guide!=(8,1) or not phase or not phase[2]):
                raise ValueError('incompatible corpus options')
            data, flags_extra, expected = layout(data, *corpus)
            flags.extend(flags_extra)
        if pair is not None:
            cut, rev, reset = pair
            if not (0 < cut < len(data) < 2**32-4 and type(rev) is bool and
                    reset in (0,1,2,3) and plan[0]==1 and count%2==0 and
                    (reset!=3 or (phase and phase[2] and not competition and not reuse))):
                raise ValueError('invalid pair')
            flags.extend([f'-DCUT={cut}', f'-DREVERSE={int(rev)}', f'-DRESET={reset}'])
            expected = struct.pack('<I', len(data)-cut if rev else cut) + (
                data[cut:]+data[:cut] if rev else data)
        if fused:
            if not competition or not competition[1]:
                raise ValueError('fused votes require adaptive competition')
            flags.append('-DFUSED_VOTES=1')
        if reuse:
            if (competition is not None or guide != (8,1) or phase is None or
                    plan != (1,32,27) or type(reuse) is not int or abs(reuse)>128):
                raise ValueError('invalid residual competition')
            flags.append(f'-DREUSE={reuse}')
        if competition is not None:
            spread, adapt = competition
            if (plan != (1,32,27) or guide != (8,1) or phase is None or
                    spread not in range(1,9) or type(adapt) is not bool):
                raise ValueError('invalid competition')
            flags.extend([f'-DCOMPETE={int(spread)}', f'-DADAPT={int(adapt)}'])
        if partition is not None:
            lag, table, split = partition
            if lag not in range(1,5) or len(table)!=256 or not 0<split<count or any(x not in (0,1) for x in table):
                raise ValueError('invalid routing partition')
            flags.extend([f'-DLAG={lag}', f'-DSPLIT={split}',
                          '-DROUTES='+','.join(str(int(x)) for x in table)])
        if phase is not None:
            initial,steer,errors = phase
            flags.extend([f'-DINITIAL={initial}', f'-DSTEER={steer}', f'-DPHASE_ERRORS={errors}'])
        if guide is not None:
            flags.extend([f'-DGUIDE={guide[0]}',f'-DSTOP={guide[1]}'])
        subprocess.run([*flags, '-O3', '-DENCODE', SOURCE, '-o', 'encode'],
                       cwd=work, check=True)
        start = time.monotonic()
        encoded = subprocess.run([work/'encode'], input=data, capture_output=True, check=True, timeout=900)
        packet = encoded.stdout
        encode = round(time.monotonic()-start, 3)
        (work/'payload').write_bytes(packet)
        image = work/'image'
        builds = {}
        for option in ('', '-fno-tree-ter', '-fno-inline'):
            subprocess.run([*flags, '-Oz', *option.split(), '-nostdlib', '-static',
                            '-no-pie', '-fno-pie', '-ffreestanding', '-fno-stack-protector',
                            '-fno-exceptions', '-fno-asynchronous-unwind-tables',
                            '-Wl,--build-id=none,-T,'+str(sfx.BASE/'image.ld'),
                            SOURCE, sfx.BASE/'packet.S', '-o', 'image'], cwd=work, check=True)
            sfx.strip_sections(image)
            builds[option] = image.read_bytes()
        chosen = min(builds, key=lambda k: len(builds[k]))
        image.write_bytes(builds[chosen])
        # Second PT_LOAD reserves the model and complete output buffer.
        ram, = struct.unpack_from('<Q', builds[chosen], 64+56+40)
        elapsed = replay(image, expected) if verify else None
        blob = image.read_bytes()
        trace = {"decisions": encoded.stderr.decode()} if block else {}
        if guide is not None:
            trace['loss_bits'] = list(map(float, encoded.stderr.split()))
        if phase is not None:
            values = trace['loss_bits']
            if corpus is not None:
                trace['switches'] = [int(x) for x in values[:-4]]
                del values[:-4]
            else:
                trace['switch'] = (int(values.pop(0)) if len(values)==5 else len(data)) if errors else len(data)//4
        return blob, dict(**trace, name=name, experts=count, width=width,
                          stream=len(packet), reader=len(blob)-len(packet),
                          total=len(blob), ram=ram, option=chosen,
                          builds={k:len(v) for k,v in builds.items()}, encode=encode, decode=elapsed, sha256=sfx.sha(blob))


def search(data, jobs=1):
    if not 0 < len(data) <= 1 << 26:
        raise ValueError('expected 1 byte through 64 MiB')
    with ThreadPoolExecutor(jobs) as pool:
        entries = list(pool.map(lambda i: candidate(data, i), range(len(MODES))))
    baseline, info = standalone.choose(data)
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp)/'baseline'
        standalone.write(image, baseline)
        replay(image, data)
    entries.append((baseline, dict(name=info['selected'], total=len(baseline))))
    winner = min(entries, key=lambda e: len(e[0]))
    return winner[0], dict(input_bytes=len(data), sha256=sfx.sha(data),
                           selected=winner[1]['name'], results=[e[1] for e in entries])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    blob, report = search(args.source.read_bytes(), args.jobs)
    if args.output:
        standalone.write(args.output, blob)
    print(json.dumps(report, indent=2))
