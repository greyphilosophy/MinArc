"""Compare full default and optional General archives, including CLI overhead."""
import hashlib
import json
import random
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def cases():
    rng=random.Random(71011)
    yield 'periodic',b'abc'*25
    yield 'text',(ROOT/'CONTRIBUTING.md').read_bytes()
    yield 'binary',bytes(range(256))*8
    yield 'mixed',b''.join(b'key %d='%i+rng.randbytes(3)+b'\n' for i in range(180))
    yield 'runs',b''.join(bytes([i])*((i*13)%48+1) for i in range(96))
    yield 'noise',rng.randbytes(2048)


def command(*args):
    cmd=[sys.executable,ROOT/'minarc.py',*args,'-j','1']
    receipt=json.loads(subprocess.check_output(cmd))
    return {key:receipt[key] for key in ('output_bytes','output_sha256','format','cpu_s',
                                         'wall_s','peak_process_KiB')}


def bench():
    rows=[]
    for name,raw in cases():
        row=dict(name=name,size=len(raw),sha=hashlib.sha256(raw).hexdigest())
        for kind,flags in [('default',['--no-hurwitz']),('optional',['--hurwitz'])]:
            with tempfile.TemporaryDirectory() as td:
                src,wire,dst=(Path(td)/s for s in ('raw','archive','restored'))
                src.write_bytes(raw)
                enc=command('compress',src,wire,*flags)
                dec=command('decompress',wire,dst)
                if dst.read_bytes()!=raw:
                    raise ValueError('recovery mismatch')
                row[kind]=dict(encode=enc,decode=dec)
        a,b=(row[k]['encode'] for k in ('default','optional'))
        if b['output_bytes']>a['output_bytes'] or (b['output_bytes']==a['output_bytes']
                and b['output_sha256']!=a['output_sha256']):
            raise ValueError('archive regression')
        print(name,a['output_bytes'],b['output_bytes'],file=sys.stderr,flush=True)
        rows.append(row)
    return dict(threads=1,chunk_mib=8,helper_bytes=(ROOT/'core/hurwitz_codec').stat().st_size,
                compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
                cases=rows)


if __name__=='__main__':
    print(json.dumps(bench(),indent=2))
