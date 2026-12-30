"""Independently price and execute the unpruned CompactSwitch alternative."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import os

import standalone as s
from bench_deflate import clock, elapsed, digest
from bench_switch import samples


def audit(case,encoder):
    name,data=case
    start=clock()
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        (work/'input').write_bytes(data)
        subprocess.run([encoder,'encode','input','base','adaptive','local'],cwd=d,
                       env=dict(os.environ,OMP_NUM_THREADS='1'),check=True)
        payload,flags=s.backend().compact_switch((work/'local').read_bytes(),len(data))
        (work/'payload').write_bytes(payload)
        s.backend().tiny(work,len(data),flags)
        blob=(work/'image').read_bytes()
        s.write(work/'verify',blob)
        if subprocess.check_output(['./verify'],cwd=d,env={})!=data:
            raise ValueError('unbounded replay failed')
        return dict(case=name,sha256=digest(data),elf_sha256=digest(blob),
                    payload=len(payload),reader=len(blob)-len(payload),
                    total=len(blob),audit=elapsed(start))


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        encoder=Path(d)/'fit'
        subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-s',
                        s.ROOT.parents[1]/'core/outcome/main.cpp','-lz','-o',encoder],
                       check=True)
        for case in samples(Path(sys.argv[1])):
            print(json.dumps(audit(case,encoder)),flush=True)
