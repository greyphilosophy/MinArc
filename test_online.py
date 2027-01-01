"""Regression tests for the public MNA1 selector and native OCM1 reader."""
import hashlib
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
cli = [sys.executable, ROOT/'minarc.py']
online = ROOT/'core/online'

def run(*args, ok=True):
    p = subprocess.run(args, capture_output=True)
    if (p.returncode == 0) != ok:
        raise AssertionError((args, p.returncode, p.stderr[-400:]))
    return p.stdout

with tempfile.TemporaryDirectory() as td:
    folder = Path(td)
    src = folder/'in'
    for label, data, expected in [
        ('ramp', bytes(range(256))*64, b'OCM1'),
        ('noise', random.Random(17).randbytes(4096), b'\x00'),
        ('repeat', bytes(8192), b'R'),
        ('small', bytes(range(256))*15, b'OCM1'),
        ('sub4k_text', b'green eyes and a coffee cup\n'*41, b'OCM1'),
        ('sub4k_noise', random.Random(19).randbytes(1024), b'\x00'),
        ('tiny', bytes(range(127)), None),
    ]:
        src.write_bytes(data)
        old, new = folder/(label+'.old'), folder/(label+'.new')
        run(*cli, 'compress', src, new, '--no-experts')
        packet = new.read_bytes()[88:]
        if expected is not None:
            assert packet.startswith(expected), label
        run(*cli, 'compress', src, old, '--general-only')
        baseline = old.read_bytes()
        assert new.stat().st_size <= len(baseline)
        if label in ('noise', 'ramp', 'small', 'sub4k_text', 'sub4k_noise'):
            challenger = run(online, 'c', src)
            assert packet == min([baseline[88:], challenger], key=len)
        if label in ('noise', 'repeat', 'sub4k_noise', 'tiny'):
            assert new.read_bytes() == baseline
        for archive in (old, new):
            out = folder/(archive.name+'.out')
            run(*cli, 'decompress', archive, out)
            assert out.read_bytes() == data
        if label == 'ramp':
            assert len(baseline) == 533 and new.stat().st_size == 318
            # Break the internal CRC but recompute the outer digest.
            bad = bytearray(new.read_bytes())
            bad[96] ^= 1
            bad[56:88] = hashlib.sha256(bad[88:]).digest()
            new.write_bytes(bad)
            run(*cli, 'decompress', new, folder/'bad', ok=False)
            assert not (folder/'bad').exists()
        if label == 'small':
            assert len(baseline) == 533 and new.stat().st_size == 318
        if label == 'sub4k_text':
            assert new.stat().st_size < len(baseline)


# Faults in the optional encoder must leave the original packet available.
from unittest.mock import patch
import minarc

def simulated(exe, args, cwd, dest=None, stdin=None):
    if exe == 'pack.py':
        args[1].write_bytes(b'FJX2' + bytes(64))
    else:
        raise RuntimeError('simulated challenger failure')

for payload in (bytes(range(256))*16, bytes(range(256))*4, bytes(range(128))):
    with tempfile.TemporaryDirectory() as d, patch.object(minarc, 'run', simulated):
        assert minarc.member(payload, Path(d)) == b'FJX2' + bytes(64)

def tied(exe, args, cwd, dest=None, stdin=None):
    if exe == 'pack.py':
        args[1].write_bytes(b'FJX2' + bytes(64))
    else:
        dest.write_bytes(b'OCM1' + bytes(64))

for payload in (bytes(range(256))*16, bytes(range(256))*4, bytes(range(128))):
    with tempfile.TemporaryDirectory() as d, patch.object(minarc, 'run', tied):
        assert minarc.member(payload, Path(d)) == b'FJX2' + bytes(64)

with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    data = bytes(1 << 20) + bytes(range(256))*64
    (d/'source').write_bytes(data)
    run(*cli, 'compress', d/'source', d/'mixed', '--chunk-mib', '1', '--no-experts')
    blob = (d/'mixed').read_bytes()
    assert blob[88:90] == b'R\0' and blob[130:134] == b'OCM1'
    run(*cli, 'decompress', d/'mixed', d/'out')
    assert (d/'out').read_bytes() == data

print('PASS: OCM1 selection, small files, fallback, compatibility, mixed frames and CRC rejection')
