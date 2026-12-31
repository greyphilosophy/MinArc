"""OCM1 per-bit probabilities, checked against the Lean predictor fixture."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    data = (b"AbCd-abc 42!\n"*4 + bytes(range(256)) + bytes([255])*160 +
            b"test words and more words\n")*2
    (d/'source').write_bytes(data)
    subprocess.run(['g++','-std=c++17','-O2','-DMINARC_TRACE','core/online.cpp',
                    '-lz','-o',d/'trace'], check=True)
    run = subprocess.run([d/'trace','c',d/'source'], capture_output=True, check=True)
    qs = run.stderr.split(b'cpu_s')[0].split()
    assert len(qs) == 7904
    assert hashlib.sha256(b' '.join(qs)).hexdigest() == (
        'ffecab4e819cc1653a4c4cf22c46673d13623b88e226cbc6fedf593b78db45f2')
    if Path('proofs/Trace.lean').is_file():
        # Primitive language CI already runs check-v1.sh in full. Compile
        # the exact trace dependency chain here in its own clean directory.
        (d/'proofs').mkdir()
        env = dict(os.environ, LEAN_PATH=str(d))
        for unit in ('Primitives', 'Mixer'):
            subprocess.run(['lean', '-DwarningAsError=true', '-o',
                            d/'proofs'/f'{unit}.olean', f'proofs/{unit}.lean'],
                           env=env, check=True)
        subprocess.run(['lean', '-DwarningAsError=true', '--run', 'proofs/Trace.lean',
                        d/'source', d/'lean-q'], env=env, check=True)
        assert (d/'lean-q').read_bytes() == b' '.join(qs)
    print('PASS: 7904 OCM1 bit probabilities')
