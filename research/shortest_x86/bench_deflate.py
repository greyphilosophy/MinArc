"""Run from this folder. Pass the directory containing the 14 Calgary files."""
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import tempfile
import time
import zlib

if __package__:
    from . import standalone as s
else:
    import standalone as s


def digest(x):
    return hashlib.sha256(x).hexdigest()


def cases(folder):
    yield 'ramp',bytes(range(32))
    yield 'pair',b'AB'*16
    yield 'greeting',b'hello world\n'*32
    yield 'noise',random.Random(42).randbytes(64)
    yield 'mixed',random.Random(37).randbytes(2000)+b'word '*2000+bytes(range(256))*50
    all_data = bytearray()
    for line in (s.ROOT.parent/'calgary.sha256').read_text().splitlines():
        checksum,name = line.split()
        data = (folder/name).read_bytes()
        if digest(data)!=checksum:
            raise ValueError(name)
        all_data.extend(data)
        yield name,data
    yield 'calgary-solid',bytes(all_data)


def clock():
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.monotonic(),time.process_time()+child.ru_utime+child.ru_stime


def elapsed(start):
    end = clock()
    return dict(wall_s=round(end[0]-start[0],6),cpu_s=round(end[1]-start[1],6),
                peak_process_KiB=max(resource.getrusage(k).ru_maxrss for k in
                                     (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)))


def run(folder):
    start = clock()
    sizes = {k:len(s.compile_reader(k)[1]) for k in ('deflate','literal','period')}
    print(json.dumps(dict(build=elapsed(start),code=sizes,threads=1,zlib=zlib.ZLIB_RUNTIME_VERSION,
                          compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0])))
    for name,data in cases(folder):
        start = clock()
        blob,row = s.choose(data)
        row.update(name=name,encode=elapsed(start),sha256=digest(data))
        for mode,program in [('decode',blob),('forced_deflate',s.image(zlib.compress(data,9,-15)))]:
            with tempfile.TemporaryDirectory() as d:
                exe = Path(d)/'decode'
                s.write(exe,program)
                start = clock()
                output = subprocess.check_output([exe],cwd=d,env={},timeout=30)
                row[mode] = elapsed(start)
                if output!=data:
                    raise RuntimeError(name)
        print(json.dumps(row))


if __name__=='__main__':
    run(Path(sys.argv[1]))
