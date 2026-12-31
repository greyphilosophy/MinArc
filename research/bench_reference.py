"""Time stock PAQ8PX and independently compare extracted bytes on Linux."""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time


def timed(command, root):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    subprocess.run(command, cwd=root, check=True, stdout=sys.stderr)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    return [time.monotonic()-start,
            after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime]


def compare(exe, source, option):
    data = source.read_bytes()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        src = root/source.name
        src.write_bytes(data)
        encode = timed([exe, option, src.name], root)
        archive, = root.glob('*.paq8px*')
        src.unlink()
        decode = timed([exe, '-d', archive.name], root)
        if src.read_bytes() != data:
            raise ValueError('reference mismatch')
        return dict(option=option, sha=hashlib.sha256(data).hexdigest(),
                    archive=archive.stat().st_size,
                    sha_archive=hashlib.sha256(archive.read_bytes()).hexdigest(),
                    encode=encode, decode=decode, exe=exe.stat().st_size,
                    peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == '__main__':
    for option in ('-8','-8L'):
        print(json.dumps(compare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), option)),
              flush=True)
