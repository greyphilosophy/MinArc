"""Benchmark all Calgary bytes in manifest order. Print one JSON receipt."""
import json
from pathlib import Path
import sys
from bench_deflate import cases
from bench_minarc import environment,replay
import machine

if __name__=='__main__':
    data=dict(cases(Path(sys.argv[1])))['calgary-solid']
    blob,r=machine.optimize(data)
    r['toolchain']=environment()
    r['independent']=replay(data,blob)
    machine.prove(r)
    print(json.dumps(r))
