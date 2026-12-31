"""Stage the historical research scripts and external checkpoint in a fresh directory."""
import hashlib
from pathlib import Path
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PIN = '5d3d3034d2d942c99c972bd6161472afefe48924d2da1a08ba88192a14b2de10'


def prepare(archive, dest):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != PIN:
        raise ValueError('Expected the original MinArc-Stream-Synthesis.zip')
    dest.mkdir()
    with zipfile.ZipFile(archive) as checkpoint:
        for name in checkpoint.namelist():
            if name.startswith(('src/', 'probe/', 'cache/')) or name in {
                'calgary.sha256', 'bench.py', 'Shtuka.lean', 'Rules.lean',
                'package.py', 'check.py', 'recapture.py', 'winner.run'
            }:
                checkpoint.extract(name, dest)
    (dest / 'winner.run').rename(dest / 'control.run')
    for name in ('tree.py', 'discover.py', 'outer.py', 'joint.py', 'fast.py',
                 'certificate.py', 'Recursive.lean'):
        shutil.copyfile(HERE / name, dest / name)


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
