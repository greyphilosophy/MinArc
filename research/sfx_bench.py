"""Reproduce the small development comparison without private inputs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def cases():
    text = b'The table holds seven apples and three pears.\n'
    noise = hashlib.shake_256(b'MinArc standalone v1').digest(2048)
    yield 'text', b''.join(text+str(i).encode()+b'\n' for i in range(100))
    yield 'binary', bytes(range(256))*8
    yield 'mixed', noise+text*50
    yield 'repeat', b'A'*8192
    yield 'noise', noise


def run():
    with tempfile.TemporaryDirectory() as td:
        src, exe = Path(td)/'src', Path(td)/'exe'
        for name,data in cases():
            src.write_bytes(data)
            r = json.loads(subprocess.check_output(
                [sys.executable,ROOT/'minarc.py','sfx',src,exe,'--lean']))
            src.unlink()
            if subprocess.check_output([exe],env={},cwd=td)!=data:
                raise RuntimeError('recovery failed')
            exe.unlink()
            print(json.dumps(dict(case=name,**r)),flush=True)


if __name__=='__main__':
    run()
