"""Opt-in x86 search. Run python -m research.shortest_x86.capacity.dual FILE."""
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


def build_plan(data, name, plan, *, verify, rate64=2, differ=0, block=0, decay=False, transfer=0, aux=(0,0,0), guide=None, phase=None, partition=None, banks=1, regional=None, observed=None, restore=None, match_feature=0, plastic=None):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        architecture, count, width = plan
        expected = data if restore is None else restore
        flags = ['g++', '-std=c++17', '-ffp-contract=off', '-march=x86-64',
                 f'-DAUX_END={aux[0]}', f'-DAUX_RATE={aux[1]}', f'-DAUX_FOLD={aux[2]}',
                 f'-DTRANSFER={transfer}', f'-fno-math-errno', f'-DSAT_DECAY={int(decay)}', f'-DSAT_BLOCK={block}', f'-DDIFFER={differ}', f'-DRATE64={rate64}', f'-DMODE={architecture}', f'-DPARALLEL={count}', f'-DEXPERT_WIDTH={width}', f'-DLENGTH={len(data)}']
        if plastic is not None:
            if (plan!=(1,64,30) or banks!=2 or guide!=(8,1) or differ!=12 or rate64!=1
                    or not phase or not phase[2] or transfer or block or aux[0] or match_feature
                    or partition is not None or restore is not None or observed is not None):
                raise ValueError('incompatible per-expert reader')
            mode,period,floor=plastic
            if (any(type(v)!=int for v in plastic) or
                    (plastic!=(0,0,0) and (mode not in (1,2,3,4,5,6,7,8,9) or (mode>=8 and floor!=2) or (mode>=6 and period!=256) or period not in (256,2048)
                                           or floor not in ((1,2) if mode>=4 else (1,2,3) if mode==3 else (0,1))))):
                raise ValueError('invalid per-expert policy')
            flags.extend(['-DOMIT_SLOT=47','-DISOLATED',f'-DTRAIN={mode}',
                          f'-DPERIOD={period}',f'-DFLOOR_RATE={floor}'])
        if banks != 1:
            if regional is not None or banks not in (2,4,8,16) or architecture != 1 or count < 8 or width > 64:
                raise ValueError('unsupported sparse capacity')
            flags.append(f'-DBANKS={banks}')
        if type(match_feature) is not int or match_feature not in (0, 1, 2):
            raise ValueError("invalid match feature")
        if match_feature:
            flags.append(f"-DMATCH_FEATURE={match_feature}")
        if observed is not None:
            flags.append("-DTOKEN_TRACE")
        if restore is not None:
            flags.append(f"-DTOKEN_OUTPUT={len(restore)}")
        if regional is not None:
            boost,persistence=regional
            if not (phase and phase[2] and guide==(8,1) and 1<=boost<=64 and 0<=persistence<=449):
                raise ValueError('regional parameters')
            flags.extend([f'-DBOOST={boost}',f'-DPERSIST={persistence}'])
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
        encoded = subprocess.run([work/'encode'], cwd=work, input=data, capture_output=True, check=True, timeout=900)
        packet = encoded.stdout
        if observed is not None:
            observed.extend((work/"observed.bin").read_bytes())
            if len(observed) != 16*len(data):
                raise ValueError("invalid trace length")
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
            if plastic is not None and plastic[0]:
                if len(values) not in (297,298):
                    raise ValueError('invalid per-expert trace')
                trace['comparison']=dict(zip(('blocks','gap','normal_gap','slope_sum','curvature_sum'),
                                             values[-9:-4]))
                counters=list(map(int,values[-297:-9]))
                trace['activity']=[counters[i:i+4] for i in range(0,288,4)]
                if plastic[0]>=6:
                    trace['moving_activity']=trace.pop('activity')
                    trace['comparison']=dict(zip(('pairs','misses','nonimproving','allowance_sum','center_sum'),
                                                 values[-9:-4]))
                elif plastic[0]>=4:
                    trace['quadratic_activity']=trace.pop('activity')
                    stats=trace['comparison']
                    stats['convex']=stats.pop('gap')
                    stats['rate_sum']=stats.pop('normal_gap')
                if plastic[0]==3:
                    trace['fractional_activity']=trace.pop('activity')
                    # Unequally spaced probes have no centered differences.
                    trace['comparison']['span']=trace['comparison'].pop('slope_sum')
                    del trace['comparison']['curvature_sum']
                del values[-297:-4]
            if regional is not None:
                trace['alarms'] = list(map(int,values[-4-count:-4]))
                del values[-4-count:-4]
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
