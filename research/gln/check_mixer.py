"""Check Lean's context keys, posterior probabilities and ranked costs."""
import os
import subprocess
from mixer import MASKS, ROOT, Path, flags_for, json, sfx, sys, tempfile

HERE = ROOT/'research/gln'


def check(w):
    os.environ['LEAN_PATH'] = str(w)
    fixture = (b"AbCd-abc 42!\n"*4 + bytes(range(256)) + bytes([255])*160 +
               b"test words and more words\n")*2
    (w/'fixture').write_bytes(fixture)
    # Compile the audited definitions unchanged. Only this temporary driver
    # executes the two exhaustive traces, in the fixture's working directory.
    for module in ('ContextTrace', 'MixTrace'):
        sfx.tool(HERE, 'lean', '-DwarningAsError=true', '-o',
                 w/(module+'.olean'), module+'.lean')
    (w/'lean-toolchain').write_bytes((ROOT/'lean-toolchain').read_bytes())
    driver = w/'RunTraces.lean'
    driver.write_text('import ContextTrace\nimport MixTrace\n'
                      '#eval traceKeys\n#eval traceFixture\n')
    sfx.tool(w, 'lean', '-DwarningAsError=true', driver)
    keys = (w/'keys.bin').read_bytes()
    if len(keys) != 131072*20:
        raise ValueError('incomplete reference keys')
    if set(MASKS) != {0, 1, 2, 4, 8, 16, 31, 17}:
        raise ValueError('review Lean and C++ trace mask coverage')
    print('65536 ordered byte pairs, 131072 key rows passed', flush=True)
    coeff = (w/'spec').read_bytes().split(b'\n', 2)[:2]
    for m in MASKS:
        flags = flags_for(m, coeff)
        if m:
            sfx.tool(w, 'g++', '-O2', *flags, HERE/'ContextTrace.cpp', '-o', 'trace')
            expected = b''.join(keys[j+i*4:j+i*4+4] for j in range(0,len(keys),20)
                                for i in range(5) if m & (1<<i))
            if sfx.tool(w, './trace') != expected:
                raise ValueError(f'key mismatch at mask {m}')
        sfx.tool(w, 'g++', '-O3', '-DMINARC_TRACE', *flags, ROOT/'core/online.cpp',
                 '-lz', '-o', 'online')
        proc = subprocess.run([w/'online', 'c', 'fixture'], cwd=w, capture_output=True, check=True)
        qs = b' '.join(proc.stderr.split(b'cpu_s')[0].split())
        if len(qs.split()) != 8*len(fixture) or qs != (w/f'q{m}').read_bytes():
            raise ValueError(f'probability mismatch at mask {m}')
        if not m and sfx.sha(qs) != 'ffecab4e819cc1653a4c4cf22c46673d13623b88e226cbc6fedf593b78db45f2':
            raise ValueError('legacy regression')
        (w/'frame').write_bytes(proc.stdout)
        if sfx.tool(w, './online', 'd', 'frame') != fixture:
            raise ValueError('frame mismatch')
        print(m, len(qs.split()), 'probabilities passed', flush=True)


if __name__ == '__main__':
    start = sfx.cpu()
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp).resolve()
        os.environ['LEAN_PATH'] = str(w)
        (w/'proofs').mkdir()
        for module in ['proofs/Primitives', 'proofs/Mixer']:
            sfx.tool(ROOT, 'lean', '-o', w/(module+'.olean'), module+'.lean')
        for module in ['Gln', 'Contexts']:
            sfx.tool(HERE, 'lean', '-o', w/(module+'.olean'), module+'.lean')
        (w/'spec').write_bytes(sfx.tool(HERE, 'lean', '--run', 'Gln.lean'))
        check(w)
    print('CPU seconds', sfx.cpu()-start)
